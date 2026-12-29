# Maximum power point tracking under generated weather

How much of the available solar energy can each tracker harvest under generated weather? The two simple trackers tied at **99.8%** to one decimal place, and adaptive P&O reached **99.3%**.

![Generated cloud pass and voltage commands](figures/cloud-pass.png)

Incoming sunlight (irradiance) falls and recovers. P&O means perturb and observe, and IncCond means incremental conductance. The P&O and IncCond lines lie almost on top of each other. The peak voltage is a reference available only to the simulator.

## Results on generated days

Each tracker tried the same four nominal steps on four tuning days. With those choices frozen, the simulation measured efficiency (solar energy harvested divided by available solar energy) on **12 new days**. Spread is the sample standard deviation across days.

| Tracker | Step (V) | Mean solar (kWh/day) | Mean efficiency | Spread (points) |
| --- | ---: | ---: | ---: | ---: |
| Perturb and observe (P&O) | 0.5 | 28.438 | 99.839% | 0.045 |
| Incremental conductance | 0.5 | 28.434 | 99.825% | 0.054 |
| Adaptive P&O | 1.0 | 28.289 | 99.315% | 0.170 |

**P&O and incremental conductance ranked equal.** Their gap of 0.014 percentage points was below the larger daily spread of 0.054 points. Adaptive P&O trailed both and dropped well below the peak voltage as sunlight returned in the chart.

Mean daily energy was 28.484 kWh available from solar, 23.009 kWh from wind and 39.137 kWh from micro-hydro. All days share a cloud profile. The controllers see only voltage and current, with ideal voltage control and noiseless measurements.

## Run

```sh
python -m pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=1200 --inplace universal-mppt.ipynb
python -m pytest
```

## Data and credits

Peter Kibet generated the weather in the notebook with fixed seeds. The project uses no external dataset, measured data or hardware.

- PV module parameters and temperature scaling. [pvlib example](https://pvlib-python.readthedocs.io/en/stable/gallery/iv-modeling/plot_singlediode.html) · [De Soto et al.](https://doi.org/10.1016/j.solener.2005.06.010)
- Wind speed breakpoints for the illustrative curve. [NREL reference turbine](https://www.nrel.gov/docs/fy09osti/38060.pdf)
- Micro-hydro power estimation and typical efficiency. [U.S. Department of Energy](https://www.energy.gov/energysaver/planning-microhydropower-system)
