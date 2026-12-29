from pathlib import Path

import nbformat
import numpy as np
import pytest


@pytest.fixture(scope="module")
def model():
    path = Path(__file__).resolve().parents[1] / "universal-mppt.ipynb"
    notebook = nbformat.read(path, as_version=4)
    namespace = {}
    for cell in notebook.cells:
        if {"models", "simulation"}.intersection(cell.metadata.get("tags", [])):
            exec(compile(cell.source, str(path), "exec"), namespace)
    return namespace


@pytest.fixture(scope="module")
def day(model):
    _, irradiance, cell_c, wind, flow, head = model["generate_weather"](model["SEED"])
    params = model["diode_parameters"](irradiance, cell_c)
    available = np.array([model["maximum_power_point"](p)[1] for p in zip(*params)])
    tracked = {name: model["simulate"](model["controller"](name, .5), params)[1] for name in model["TRACKERS"]}
    return available, tracked, model["wind_power"](wind), model["hydro_power"](flow, head)


def test_sources_stay_within_ratings(model, day):
    available, tracked, wind, hydro = day
    for power in (available, *tracked.values()):
        assert np.all((0 <= power) & (power <= model["SOLAR_RATING_W"]))
    assert np.all((0 <= wind) & (wind <= model["WIND_RATING_W"]))
    assert np.all((0 <= hydro) & (hydro <= model["HYDRO_RATING_W"]))

    bright_cold = model["diode_parameters"](1200, 5)
    assert model["maximum_power_point"](bright_cold)[1] == model["SOLAR_RATING_W"]
    speed = [0, model["CUT_IN_M_S"], model["RATED_M_S"], model["CUT_OUT_M_S"] - 0.1,
             model["CUT_OUT_M_S"], 40]
    rating = model["WIND_RATING_W"]
    np.testing.assert_array_equal(model["wind_power"](speed), [0, 0, rating, rating, 0, 0])
    assert model["hydro_power"](0.2, 15) == model["HYDRO_RATING_W"]


def test_tracking_efficiency_never_exceeds_one(model, day):
    available, tracked, _, _ = day
    for power in tracked.values():
        assert 0 < model["tracking_efficiency"](power, available) <= 1
        assert np.all(power <= available + 1e-8)
        assert np.all(power[available == 0] == 0)


@pytest.mark.parametrize("irradiance, cell_temp_c", [(2, 15), (180, 42), (650, 55), (1000, 25), (1200, 5)])
def test_solver_agrees_with_fine_voltage_search(model, irradiance, cell_temp_c):
    params = model["diode_parameters"](irradiance, cell_temp_c)
    best_v, best_w = model["maximum_power_point"](params)
    # Cover the full generating curve with a 1 mV grid, including past open circuit.
    grid_v = np.linspace(0, 90, 90_001)
    curve_w = grid_v * model["module_current"](grid_v, params) * model["MODULES"]
    grid_peak = curve_w.argmax()
    assert 0 < grid_peak < len(grid_v) - 1
    assert abs(best_v - grid_v[grid_peak]) <= 0.001
    assert best_w == pytest.approx(min(curve_w[grid_peak], model["SOLAR_RATING_W"]), abs=1e-4)


@pytest.mark.parametrize("name", ["P&O", "IncCond", "Adaptive P&O"])
@pytest.mark.parametrize("start, sign", [(35., 1), (50., -1)])
def test_static_direction(model, name, start, sign):
    command = model["controller"](name, .5)
    params = model["diode_parameters"](1000, 25)

    def current(v):
        return model["MODULES"] * float(model["module_current"](v, params))

    v = command(start, current(start))
    assert v > start
    assert sign * (v * current(v) - start * current(start)) > 0
    assert sign * (command(v, current(v)) - v) > 0


@pytest.mark.parametrize("name", ["P&O", "IncCond", "Adaptive P&O"])
def test_dark_and_light_match(model, name, monkeypatch):
    # Force identical sensor histories even with different plant parameters.
    traces = []
    for sun in (0, 900):
        readings = iter([1., 1.1, 0., 0., .9, .8])
        monkeypatch.setitem(model, "module_current", lambda v, p: next(readings))
        params = model["diode_parameters"](np.full(6, sun), np.full(6, 25))
        v, power = model["simulate"](model["controller"](name, .5), params)
        np.testing.assert_allclose(np.diff(v[2:5]), [-.5, -.5])
        traces.append((v, power))
    np.testing.assert_array_equal(*traces)
