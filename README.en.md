# wood-boiler-heat-analysis

Heat balance of a house with a 20 kW wood-gasification boiler and a 295 l hot-water tank: instrument readings taken from phone photos, a degree-day model of the wood the house needs per day and per season, and 8 charts drawn with NumPy, pandas, Matplotlib and seaborn.

Polish version (main): [README.md](README.md).

![One day of firing](charts/en/01-firing-day.png)

## The boiler room

| Element | Data |
|---|---|
| Boiler | ATMOS DC18S, wood gasification, 20 kW, 66 dm³ chamber, logs up to 330 mm |
| Pump controller | KG Elektronik CS-08; shows the boiler and the hot-water tank temperature |
| Circulation pump | IBO Beta 25-40/180, 13 W in Auto mode |
| Thermostatic valve | ESBE, 60 °C |
| Mixing valve | scale 0–10, set to about 4.5 |
| Hot-water tank | Schüco 300-2 L2, 295 l; drinking water up to 95 °C and 6 bar |
| Tank gauge | Afriso thermometer and pressure gauge, scale 0–4 bar |
| System | open vented, no buffer tank |

Schematic with the latest readings (labels in Polish): [docs/boiler-room.html](docs/boiler-room.html), one offline file. A solid line is a connection seen in a photo; a dashed line is a connection still to confirm.

![Boiler-room schematic](docs/boiler-room.png)

## Results

Output of `python analysis/charts.py`, run on 2026-12-09 on the data in `data/`.

| Question | Answer |
|---|---|
| Wood per day at 0 °C outdoors | 31 kg (17–50 kg across the band of the house-loss coefficient) |
| Wood per day at −10 °C | 49 kg |
| Wood for December to February | 2 767 kg, 6.9 stacked m³, 31 kg a day |
| Wood for the season October 2026 to April 2027 | 5 140 kg, 12.8 stacked m³ (band 2 634–9 948 kg) |
| Mean boiler output in one afternoon of firing | 11.8 kW (13.5 kg of wood in 3.9 h) |
| Heat taken by the hot-water tank, 34 → 57 °C | 7.8 kWh; 370 l of water at 40 °C afterwards |
| Boiler dial against the controller sensor | the dial reads 5 K lower |
| Thermal expansion of the tank water at 57 °C | +4.5 l |
| Wood price at which night-rate electricity costs the same | 883 zł per stacked m³ (728–1 059) |
| Electricity of pump, fan and controller | 1.61 kWh per day of firing |

| | |
|---|---|
| ![Wood per day](charts/en/06-wood-per-day.png) | ![Wood per month](charts/en/05-wood-per-month.png) |
| ![Tank charging](charts/en/02-tank-charging.png) | ![Degree-days](charts/en/04-degree-days.png) |
| ![Instruments](charts/en/03-instruments.png) | ![Water expansion](charts/en/07-water-expansion.png) |
| ![Heat cost](charts/en/08-heat-cost.png) | |

## Quick start

```sh
git clone https://github.com/maciejszulia/wood-boiler-heat-analysis.git
cd wood-boiler-heat-analysis
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python analysis/charts.py --test   # assertions on every formula
.venv/bin/python analysis/charts.py            # writes charts/*.png with Polish labels, prints the numbers
.venv/bin/python analysis/charts.py --lang en  # English charts in charts/en/
```

## How it works

1. A phone photo of each instrument becomes one row of `data/readings.csv`: time from the photo, sensor, value, unit and a flag that tells a digital display (`certain` = 1) from an analog dial read by eye (`certain` = 0). Wood loads go to `data/loads.csv` with a mass estimated from the chamber photo.
2. `data/daily_temps.csv` holds 5 years of daily mean outdoor temperatures (Open-Meteo archive). `data/params.json` holds every parameter of the model with its unit.
3. `analysis/charts.py` computes the model and draws the charts.

Heat a kilogram of wood delivers, with heating value $W$ and boiler efficiency $\eta$:

$$E = m \, W \, \eta$$

Wood for a day with mean outdoor temperature $\bar T$, house-loss coefficient $H$, base temperature $T_b$ and mean hot-water power $P_{dhw}$:

$$m_d = \frac{24 \, H \, \max(0,\ T_b - \bar T) + 24 \, P_{dhw}}{W \, \eta}$$

Hot-water power is the daily draw plus the standing loss of the tank ($V_d$ litres a day at use temperature $T_u$, cold water $T_c$, tank set point $T_s$, room $T_r$, cooling constant $\tau$):

$$P_{dhw} = \frac{V_d \, \rho \, c_p \, (T_u - T_c)}{3600 \cdot 24} + \frac{C \, (T_s - T_r)}{\tau}, \qquad C = \frac{V \rho c_p}{3600}$$

A month sums the degree-days of its days. A measured day counts once. Any other day takes the same date from each of the 5 years before, which gives 5 sums: their mean with $H$ is the estimate, the smallest sum with the low $H$ and the largest sum with the high $H$ are the band.

Water at use temperature in the tank at temperature $T$, with layer-mixing factor $f$:

$$V_{use} = f \, V \, \frac{T - T_c}{T_u - T_c}$$

Cost of heat from wood priced $c$ per stacked m³ that weighs $k$ kg:

$$c_{heat} = \frac{c}{k \, W \, \eta}$$

Chart colours follow a fixed 4-colour order checked for colour-blind separation; every series also has its own marker and a direct label.

## Limits

- The house-loss coefficient $H = 0.26$ kW/K (band 0.14–0.44) is an assumption from the floor area and a typical yearly demand. It sets the width of every wood band. A week of weighed loads will replace it with a measured value.
- Load masses are estimates from photos, not weights.
- Analog dials are read to about ±2 K.
- The data covers one afternoon and one night of firing; the season figures come from the model and the temperature archive, not from a logged season.
- Days after the last measured day use past years, not a weather forecast.

## License and author

MIT. Author: Maciej Szulia.
