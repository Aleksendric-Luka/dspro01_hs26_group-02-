# Project Report

*The project will be structured using the CRISP-DM framework. Details about the framework can be found [here](https://www.datascience-pm.com/crisp-dm-2/). We will not conduct the deployment step. This page will serve as your project report. The current content provides a rough structure and helps you keep track of the deadlines for each deliverable. The first- and second-level headings should remain as provided in the template. All other content can be freely edited and adapted to your project.*

## Project Details

> ⚠️ **Deliverable - 24.09.2026:** Add the names of all team members and their non-binding tasks. Invite all coaches to your repositories.

### Team Members

| Name | Major task |
|--------|------------|
| Simon | Focus on energy data preparation and EDA; shared responsibility for modelling, evaluation, and the Streamlit dashboard.           |
| Luka | Focus on weather data preparation and EDA; shared responsibility for modelling, evaluation, and the Streamlit dashboard.           |


### Project Name

> ⚠️ **Deliverable - 15.10.2026:** Define a project name.

The Duck Curve Forecaster

### Pitch

> ⚠️ **Deliverable - 15.10.2026:** Write a short pitch.

*Write a 3 to 5 sentence pitch using [this](https://www.linkedin.com/posts/maabrahams_how-to-make-a-compelling-quick-pitch-activity-7179128237782970369-Qa6o/) as a guideline.*

**Our Pitch:**
What if energy planners could anticipate tomorrow’s midday dip and evening rise in Switzerland’s residual electricity demand? We will use machine learning, historical electricity data and archived weather forecasts to predict hourly demand remaining after solar generation, helping planners assess when flexible resources may be needed. For example, our dashboard will highlight the predicted midday trough and evening ramp, allowing storage and generation planners to prepare for changing power requirements. Beyond displaying forecasts, we will compare our model with a simple previous-week baseline and show its accuracy and limitations on unseen data.

> [!NOTE]
> **Update (02.12.2026) – revised pitch.** We now use five years of data and a transparent linear regression instead of a generic machine-learning model. The models use observed (historical) weather.
>
> **Revised pitch:** What if energy planners could anticipate tomorrow’s midday dip and evening rise in Switzerland’s residual electricity demand? Using five years of Swiss electricity and weather data (2021–2025), we forecast the hourly demand remaining after solar generation one day ahead – with a transparent regression model that also tracks the rapid growth of solar capacity. Our dashboard highlights the predicted midday trough and evening ramp, so storage and generation planners can prepare for changing power requirements. We compare the model with a simple previous-week baseline and show its accuracy and limitations on an unseen year.

---

# 1. Business Understanding

## Problem Statement

> ⚠️ **Deliverable - 22.10.2026:** Write a short problem statement.

Due to the rapid expansion of photovoltaics in Switzerland, the residual load (grid load minus solar generation) drops massively at midday on sunny days, posing critical challenges for grid operators regarding grid stability and balancing power planning. Since the magnitude of this so-called "duck curve" effect depends heavily on short-term weather fluctuations, without precise day-ahead forecasting models based on weather forecasts, a reliable planning basis for operational congestion management on the following day is lacking.

> [!NOTE]
> **Update (02.12.2026) – scope clarified and problem quantified.** Our forecast covers Switzerland as a whole. It therefore supports national planning of flexibility (storage, flexible generation, imports) rather than local congestion management, which would require grid-level data. The data confirm the problem: per W/m² of sunshine, Swiss solar output grew 2.5-fold from 2021 to 2025. Over the same period, the mean April–September midday trough of the residual load fell from about 6,200 MW to about 4,600 MW, and the evening ramp roughly tripled.

## Goals

> ⚠️ **Deliverable - 22.10.2026:** Formulate goals for you project.

- **Data Preparation:** Create a reproducible dataset containing 8,760 complete hourly records for 2025 by combining Swiss electricity data with equally weighted weather data from seven locations, aligning timestamps in Europe/Zurich, and calculating residual load as load - solar.

- **Model Training & Testing:** Train a regression model to predict hourly residual load using weather and calendar features, applying a chronological 80/20 split and evaluating predictions on the unseen test period using MAE and RMSE.

- **Presentation & Interpretation:** Present predicted and observed residual-load curves and test metrics in an interactive Streamlit dashboard, compare performance with a previous-week baseline, and explain prediction errors and limitations, particularly that historical weather inputs do not establish operational day-ahead forecasting performance.

> [!NOTE]
> **Update (02.12.2026) – goals adjusted to the extended data set.**
> - **Data Preparation:** The data set now covers 2021–2025 with 43,824 complete hourly records: four training years and the test year 2025. Two timing corrections were added: radiation is aligned to the hour-start convention of the energy data, and a one-hour shift in the Energy-Charts load series is corrected.
> - **Model Training & Testing:** The chronological 80/20 split is implemented as training on 2021–2024 and testing on all hours of 2025. Two experiments compare weather-only models (A) with weather + calendar models (B). A PV capacity proxy accounts for the growth of solar. Besides MAE and RMSE, we report R², bias and duck-curve metrics (trough and ramp error). A random 80/20 split is shown only to illustrate why it overstates accuracy.
> - **Presentation & Interpretation:** Implemented as a five-page Streamlit dashboard (see section 4).

---

# 2. Data Understanding

## Data Sources

> ⚠️ **Deliverable - 12.11.2026:** Define data sources.

The project combines hourly Swiss electricity data with hourly weather data from seven Swiss locations.

| Data source | Description |
|-------------|-------------|
| Fraunhofer ISE Energy-Charts – Public Power API            | Country-level electricity data for Switzerland (country=ch). We retain the Unix timestamp (unix_seconds), electricity load (load, MW), and solar generation (solar, MW). The request covers 1 January 2024–28 October 2026; the downloaded CSV contains 24,752 rows and ends at 07:00 on 28 October 2026, Swiss local time.            |
| Open-Meteo – Historical Weather API            | Hourly historical weather data for 2025: air temperature at 2 m (temperature_2m, °C) and shortwave radiation (shortwave_radiation, W/m²). The raw dataset contains 61,320 records: 8,760 per location across seven locations.            |

API requests used:
- [Energy-Charts request](https://api.energy-charts.info/public_power?country=ch&start=2024-01-01&end=2026-10-28)
- [Open-Meteo request](https://archive-api.open-meteo.com/v1/archive?latitude=47.37,47.55,46.94,46.20,46.23,46.00,46.85&longitude=8.54,7.59,7.44,6.14,7.36,8.95,9.53&start_date=2025-01-01&end_date=2025-12-31&hourly=temperature_2m,shortwave_radiation&timezone=auto)

The requested coordinates correspond approximately to Zurich, Basel, Bern, Geneva, Sion, Lugano, and Chur

> [!NOTE]
> **Update (02.12.2026) – five years of data (2021–2025).** Both sources were downloaded again for 1 January 2021 – 31 December 2025, so that the models can be trained on four years and tested on one unseen year.
> - **Energy-Charts** (`data/raw data/energy-data_2021-2025.csv`): 43,824 hourly rows from 1 January 2021 00:00 to 31 December 2025 23:00 (Swiss local time) with the columns unix_seconds, load and solar. Each timestamp marks the **start** of its hour. No missing values, no duplicate rows.
> - **Open-Meteo** (`data/raw data/weather-data_2021-2025.json`): one record per location with 43,824 hours each, i.e. 306,768 location-hours. `temperature_2m` is an instantaneous value. `shortwave_radiation` is the mean of the **preceding** hour, so its timestamp marks the **end** of the averaged hour (see section 3). The JSON gives local standard time (UTC+1) all year, without daylight-saving jumps.
> - The CSV `data/raw data/weather-data_2021-2025.csv` used earlier is no longer needed; its content is now created in `data/interim/` (section 3).
>
> API requests used:
> - [Energy-Charts request 2021–2025](https://api.energy-charts.info/public_power?country=ch&start=2021-01-01&end=2025-12-31)
> - [Open-Meteo request 2021–2025](https://archive-api.open-meteo.com/v1/archive?latitude=47.37,47.55,46.94,46.20,46.23,46.00,46.85&longitude=8.54,7.59,7.44,6.14,7.36,8.95,9.53&start_date=2021-01-01&end_date=2025-12-31&hourly=temperature_2m,shortwave_radiation&timezone=auto)

## Exploratory Data Analysis

> ⚠️ **Deliverable - 12.11.2026:** Conduct an exploratory data analysis.

The EDA checks data structure, completeness, exact duplicate rows, numerical ranges, and temporal patterns. It is currently implemented in two dedicated notebooks:
- notebooks/01_data_understanding_energy.ipynb
- notebooks/01_data_understanding_weather.ipynb

> [!NOTE]
> **Update (02.12.2026) – EDA extended to 2021–2025.** Both notebooks now check completeness for all five years. Their figures use only the training years 2021–2024, so that 2025 stays unseen until the test. Code shared by all notebooks moved to the package `src/`: `config.py` (paths, time zone, periods, sites, colours), `data_io.py` (reading and writing with time zones), `checks.py` (hourly coverage checks that stop the notebook on errors) and `style.py` (figure style and saving).

### Data Quality

| Aspect | Result |
|---------|-------------|
| Coverage        | Both prepared datasets contain all 8,760 expected hourly records for 2025, with no gaps or unexpected timestamps.            |
| Data types        | Measurements are numeric, and timestamps are converted from Unix seconds or strings to timezone-aware datetimes and exported in ISO 8601 format.            |
| Missing values        | Filtering to 2025 excludes all missing energy values, while weather and merged data are complete without imputation.            |
| Duplicates        | Neither raw dataset contains exact duplicate rows, and timestamps are unique after weather aggregation.            |
| Plausibility        | Temperature (−12.4–37.1 °C) and radiation (0–966 W/m²) show plausible ranges, with valid nighttime zeros and no automatic outlier removal.            |
| Time alignment and merge        | Both datasets are aligned to Europe/Zurich, accounting for daylight saving time, and merged one-to-one into 8,760 complete rows.            |

> [!NOTE]
> **Update (02.12.2026) – data quality for 2021–2025.**
> - **Coverage:** Raw and prepared data contain all 43,824 expected hourly records of 2021–2025, including the leap day 2024 and all clock changes.
> - **Missing values:** None in the raw energy and weather data of 2021–2025. No imputation, except one interpolated hour at the start of each corrected load block (section 3).
> - **Duplicates:** None in either raw data set.
> - **Plausibility:** Site temperatures range from −16.8 to 38.3 °C and radiation from 0 to 980 W/m², with valid nighttime zeros.
> - **Time alignment:** We found two timing issues. Open-Meteo stamps radiation at the end of the averaged hour, and the Energy-Charts load runs one hour early in January–August 2023 and throughout 2025. Both are corrected in section 3.

### Insights

1. **Electricity load:** The daily load pattern provides the demand baseline from which solar generation is subtracted to investigate midday residual-load troughs and evening ramps.

2. **Solar generation:** The midday peak and substantial variation between days support investigating the duck-curve effect, although residual-load plots are still needed to quantify it.

3. **Temperature:** Pronounced seasonal temperature variation motivates its inclusion as a potential predictor of electricity demand, although its relationship with load remains to be tested.

4. **Radiation:** The strong daily radiation cycle makes it a relevant candidate predictor of solar generation and the resulting midday reduction in residual load.

5. **Suitability:** The 8,760 complete hourly records support initial residual-load modelling, but one year and equal regional weighting limit representativeness, while operational day-ahead performance requires evaluation with weather forecasts available at prediction time.

> [!NOTE]
> **Update (02.12.2026) – additional insights from five years.**
>
> 6. **Solar growth:** The peak of the mean daily solar profile rose from about 1,100 MW (2021) to about 2,200 MW (2024). Per W/m² of radiation, Switzerland produced 2.26 MW of solar power in 2021 and 5.70 MW in 2025. A model with a fixed radiation coefficient therefore underestimates solar output in the test year; this motivates the PV capacity proxy (section 4).
> 7. **Radiation timestamps:** `shortwave_radiation` describes the hour before its timestamp, while the energy data describe the hour after it. Without alignment, solar output would be explained by the radiation of the previous hour.
> 8. **Suitability (replaces insight 5):** 43,824 complete hourly records allow a chronological test on a full unseen year. Operational day-ahead performance still requires evaluation with weather forecasts available at prediction time.

### Visualizations

The EDA notebooks contain four boxplots:
- Swiss electricity load by local hour of day, 2025.
- Swiss solar generation by local hour of day, 2025.
- Monthly air temperature across seven Swiss locations, 2025.
- Shortwave radiation by recorded hour across seven Swiss locations, 2025.

The entire set of visualizations can be found in `figures/eda`.

> [!NOTE]
> **Update (02.12.2026) – figures based on the training years 2021–2024.** The EDA figures in `figures/eda` now show:
> - Swiss electricity load by local hour of day, 2021–2024 (boxplot).
> - Mean daily solar generation profile per year, 2021–2024 (one line per year; shows the growth of solar).
> - Monthly air temperature across seven Swiss locations, 2021–2024 (boxplot).
> - Hourly shortwave radiation by season and recorded hour, 2021–2024 (four boxplots).
> - Mean April–September residual load per year, 2021–2024 (created in `02_data_preparation_energy`; shows the deepening duck curve).

---

# 3. Data Preparation
*Data preparation (also known as feature engineering) consists of steps such as cleaning, filtering, joining, [aggregating](https://www.geeksforgeeks.org/python/grouping-and-aggregating-with-pandas/), [normalizing](https://www.geeksforgeeks.org/python/data-normalization-with-pandas/), and transforming the data. The goal is to have one dataset that contains all features and is ready to be used in the follow-up data modeling. All data preparation is contained in one notebook that may use modular code. Data preparation is not a deliverable but goes hand in hand with the follow-up step of data modeling.*

- Notebook to run the data preparation: [02_data_preparation.ipynb](notebooks/02_data_preparation.ipynb)
- Reusable, modular code is outsourced to separate `.py` files: [src/data_preparation.py](src/data_preparation.py)

> [!NOTE]
> **Update (02.12.2026) – three notebooks and a shared `src/` package.** The single notebook and the file `src/data_preparation.py` listed above were replaced by:
> - [02_data_preparation_energy.ipynb](notebooks/02_data_preparation_energy.ipynb): converts Unix seconds to Swiss local time, checks coverage, corrects the load timing shift and calculates `residual_load`. Output: `data/processed data/energy-data_2021-2025.csv`.
> - [02_data_preparation_weather.ipynb](notebooks/02_data_preparation_weather.ipynb): converts the JSON into a site-level table (`data/interim/weather-sites_2021-2025.csv`), aligns radiation and averages the seven sites. Output: `data/processed data/weather-data_2021-2025.csv`.
> - [02_data_preparation_merge.ipynb](notebooks/02_data_preparation_merge.ipynb): joins energy and weather on time instants (one-to-one), validates the radiation alignment and exports `data/merged data/energy-weather_2021-2025.csv` (43,824 rows).
> - Modular code in [src/](src): `config.py`, `data_io.py`, `checks.py`, `corrections.py` (load timing) and `features.py` (calendar features).
>
> **Key preparation steps:**
> 1. **Radiation alignment:** Each site's radiation is shifted back by one hour (`shift(-1)`) so that the value stamped *t* describes the hour *t* to *t + 1*, like the energy data. Evidence: read as end-of-hour values, the radiation-weighted mean time of day is 11:27 UTC, one minute from the sites' mean solar noon (11:28 UTC). Read as start-of-hour values, it would be one hour late. After alignment, solar correlates best with radiation of the same timestamp, in every year. The last hour of 2025 (night) is set to 0.
> 2. **Load timing correction:** Each day's load profile is compared with the mean 2021–2022 profile of the same month and day type, once as it is and once moved one hour later. In normal months about 9 % of the days look one hour early; in January–August 2023 it is 64 %, in 2025 92 %. Morning rise, lunch dip and evening peak all come one hour early, while solar is not affected. Both blocks start on 1 January, which points to data processing rather than behaviour. Their load is moved one hour later (`src/corrections.py`, block limits in `config.LOAD_SHIFT_BLOCKS`). Afterwards, 14 % of the days in 2025 look early.
> 3. **Residual load:** `residual_load = load − solar`. Unlike Energy-Charts' own residual load, wind is not subtracted, because the project is about the solar-driven duck curve and Swiss wind generation is small.
> 4. **Merge and checks:** Energy and weather are joined on time instants instead of text. Every step stops with an error if an hour is missing, duplicated or incomplete.

## Features

*List and describe each feature.*

| Feature | Description |
|---------|-------------|
| timestamp        | 	Hourly time key in ISO 8601 format with an explicit Swiss winter/summer offset. Used for joining, ordering, and chronological evaluation.            |
| load        | 	Historical Swiss electricity load in MW            |
| solar        | 	Historical Swiss solar generation in MW.            |
| temperature_2m        | 	Arithmetic mean of air temperature at 2 m across the seven locations, in °C, rounded to four decimal places.            |
| shortwave_radiation        | Arithmetic mean of shortwave radiation across the seven locations, in W/m², rounded to four decimal places.            |
| residual_load        | Calculated as load - solar, in MW. This is the quantity to predict, not an input feature            |

> [!NOTE]
> **Update (02.12.2026) – changed and additional features.**
>
> | Feature | Description |
> |---------|-------------|
> | load | Now corrected for the one-hour shift in January–August 2023 and 2025. |
> | shortwave_radiation | Now aligned to the hour-start convention (value stamped *t* = mean of *t* to *t + 1*). |
> | shortwave_radiation_&lt;site&gt; | Aligned radiation of each of the seven sites (e.g. `shortwave_radiation_zurich`), in W/m². Used in model A2. |
> | hour, weekday, month | Calendar features from the local timestamp. Created in `src/features.py` during modelling. |
> | is_holiday | 1 if the day is a public holiday in at least half of the Swiss cantons (including Good Friday, Easter Monday, Whit Monday and St Stephen's Day). |
> | is_offday | 1 on weekends and public holidays. |
> | temperature_2m_sq | Squared temperature, so the linear model can capture the curved effect of heating and cooling. |
> | pv_factor | MW of solar output per W/m² of radiation over the last 28 days, shifted by 48 hours (PV capacity proxy). |
> | solar_proxy | Expected solar output in MW: `pv_factor × shortwave_radiation`. |
> | baseline | Residual load of the same hour one week (168 hours) earlier. Used as the reference forecast, not as a model input. |

---

# 4. Data Modeling

> ⚠️ **Deliverable - 03.12.2026:** Summarize the data modeling approach.

## Concept
*Describe the data modeling approach in a few sentences. Which major tasks have to be performed? Which types of models are used (why)? What are the results? The goal of DSPRO1 is not to implement complex ML algorithms but to tell a coherent data story. A dashboard visualisation or a classical statistical analysis cab be sufficient in terms of data modeling.*

We forecast the Swiss residual load for every hour of the next day. The forecast is issued at noon on the day before, so a model may only use information available at that time. Our main model B1 – a linear regression with weather, calendar and a PV capacity proxy – reaches a mean absolute error of 503 MW on the unseen year 2025, 29 % lower than a previous-week baseline.

**Major tasks**

1. **Build the model features** from the merged data set: calendar features, the PV capacity proxy and the baseline (`src/features.py`).
2. **Split the data** chronologically: train on 2021–2024, test on all 8,760 hours of 2025.
3. **Train linear regressions** in two experiments and compare them with the baseline.
4. **Evaluate** with MAE, RMSE, R², bias and two duck-curve metrics, for all hours and for summer middays and evenings.
5. **Export** forecasts, metrics and coefficients for the Streamlit dashboard.

**Model type: ordinary least squares linear regression.** Every coefficient is a number in MW that we can explain, which suits a project whose message must be told in a few minutes. Temperature enters with a squared term so that the model can capture heating and cooling demand. The one relationship that is clearly not stable over time – the growth of solar capacity – is handled explicitly by the capacity proxy instead of by a more flexible model.

**PV capacity proxy.** Per W/m² of sunshine, Swiss solar output grew from 2.26 MW (2021) to 5.70 MW (2025). A model with a fixed radiation coefficient learns the average of the training years and expects far too little solar in 2025. The proxy measures the current relationship from recent data:

- `pv_factor` = sum of solar ÷ sum of radiation over the last 28 days, shifted by 48 hours;
- `solar_proxy` = `pv_factor` × radiation of the target hour = expected solar output in MW.

28 days are long enough to average out cloudy and sunny weeks and short enough to follow new installations. The 48-hour delay keeps the window strictly in the past: every target hour lies at most 36 hours after the forecast is issued, so the newest value used is at least 12 hours old. There is no leakage from the target hour or the test period's future. On 2025 summer middays, a fixed relationship underestimates solar output by 1,667 MW on average, the proxy by only 178 MW.

**Two experiments.**

| Experiment | Question | Variants |
|---|---|---|
| A · weather only | How much of the residual load can weather explain on its own? | **A0** temperature, temperature², radiation · **A1** = A0 + capacity proxy · **A2** = A1 with the radiation of the seven sites instead of their mean |
| B · weather + calendar | How much prediction power does the calendar add? | **B0** = A0 + calendar · **B1** = A1 + calendar (main model) |

The calendar enters as one-hot features: hour × day type (working day or weekend/holiday), weekday, month and public holiday. The date is not used as a number, because a linear model would turn it into a straight trend and extend it into 2025.

**Splits and baseline.** The main evaluation is a **chronological hold-out split (out-of-time test)**: training on 2021–2024, testing on 2025. With four training years and one test year, this is the chronological 80/20 split of our goals. For comparison, we also use a **random hold-out split** (20 % of all hours, seed 42). It is optimistic, because test hours lie between training hours of the same days and about 80 % of 2025 is part of the training data. The **baseline** forecasts each hour with the residual load of the same hour one week earlier.

**Results on the test year 2025 (chronological hold-out, MW)**

| Model | Features | MAE | RMSE | R² | Bias summer midday | Trough error | Ramp error |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline | same hour last week | 707 | 997 | 0.50 | −1 | 1,204 | 1,182 |
| A0 | weather | 814 | 1,004 | 0.50 | +974 | 1,454 | 1,939 |
| A1 | weather + proxy | 773 | 935 | 0.56 | −656 | 759 | 586 |
| A2 | A1 with 7 sites | 755 | 918 | 0.58 | −654 | 795 | 587 |
| B0 | weather + calendar | 562 | 742 | 0.73 | +802 | 1,136 | 1,330 |
| **B1** | **weather + calendar + proxy** | **503** | **665** | **0.78** | **−696** | **726** | **557** |

Bias = forecast − actual; summer midday = April–September, 11:00–15:59. Trough error and ramp error are measured day by day from April to September: trough = lowest value between 10:00 and 16:59, ramp = highest value between 17:00 and 22:59 minus the trough.

**Main findings**

1. **The calendar is the biggest lever.** From A1 to B1 the MAE falls by 35 %, and R² rises from 0.56 to 0.78. Weather alone does not beat the baseline; with the calendar, B1 is 29 % better.
2. **The capacity proxy makes the duck visible.** Without it, models expect the solar output of 2021–2024 and forecast summer middays far too high (B0: +802 MW). With it, the day-by-day ramp error falls from 1,330 to 557 MW. B1's coefficient for `solar_proxy` is −0.95: each MW of expected solar lowers the residual load by almost one MW, as the definition `residual_load = load − solar` predicts.
3. **A random split would hide the drift.** On the random hold-out, B1 reaches an MAE of 471 MW and a summer-midday bias of only −57 MW. On the honest chronological test, it is 503 MW and −696 MW.
4. **Seven sites add little.** A2 improves on A1 by only 18 MW, so experiment B keeps the mean radiation.
5. **Open issue: midday load in 2025.** B1 forecasts summer middays about 700 MW too low. The solar side is right, but the midday load on summer working days is about 670 MW higher in 2025 than in 2024. In exactly the two blocks with the timing shift, the load rises with extra sunshine instead of falling. This points to a different definition of the load series in these periods (for example including pumped-storage pumping), which a model trained on 2021–2024 cannot learn. We will clarify this with Energy-Charts during the evaluation.
6. **Correcting the load timing pays off.** Trained on the uncorrected load, B1 reaches an MAE of 530 MW and a ramp error of 744 MW; with the correction, 503 MW and 557 MW.

All models use observed weather, which corresponds to a perfect weather forecast. Real day-ahead errors would be larger; this will be tested in the evaluation with archived weather forecasts.

## Implementation
*Make a reference to the notebook and scripts used for performing the data modeling. Sketch a diagram that contains all major tasks and notes for the corresponding implementation.*

- Notebooks to run the data modeling (run A before B):
  - [03_data_modelling_A.ipynb](notebooks/03_data_modelling_A.ipynb) – experiment A, including the rationale and check of the capacity proxy.
  - [03_data_modelling_B.ipynb](notebooks/03_data_modelling_B.ipynb) – experiment B, comparison with A, analysis of the midday bias.
- Reusable, modular code is outsourced to separate `.py` files:
  - [src/features.py](src/features.py) – calendar features, capacity proxy, baseline and feature matrices.
  - [src/modelling.py](src/modelling.py) – model variants, splits, training and scoring.
  - [src/metrics.py](src/metrics.py) – MAE, RMSE, R², bias and duck-curve metrics.
  - [src/plots.py](src/plots.py) – recurring figures of the modelling notebooks.
  - [src/config.py](src/config.py) – shared constants such as test start, window lengths and colours.
- Outputs: forecasts, metrics and coefficients in `data/predictions/`; figures in `figures/modelling/`.
- Dashboard: [app/streamlit_app.py](app/streamlit_app.py) with the pages in [app/views/](app/views). Start it from the repository root with `streamlit run app/streamlit_app.py`. The dashboard only reads the exported files; it does not train any model.

| Page | Content |
|---|---|
| The Duck | Key figures and the mean daily residual load per year, 2021–2025 |
| Data | Sources, pipeline and the four data findings (solar growth, radiation timestamps, load timing shift, load definition 2025) |
| Forecast | One day of 2025: actual vs B1, baseline and optional A1/B0, with a what-if slider for more PV capacity |
| Evaluation | All models and splits, error by hour and month, learned daily routine |
| Limits & Outlook | Limitations and next steps |

Run order of the whole project: `01_data_understanding_energy` → `01_data_understanding_weather` → `02_data_preparation_energy` → `02_data_preparation_weather` → `02_data_preparation_merge` → `03_data_modelling_A` → `03_data_modelling_B` → dashboard.

```mermaid
flowchart TD
    M["Merged data set<br/>data/merged data/energy-weather_2021-2025.csv<br/>43,824 hours"] --> F["Build features · src/features.py<br/>calendar · PV capacity proxy · baseline (lag 168 h)"]
    F --> S["Split · src/modelling.py<br/>chronological hold-out: train 2021–2024, test 2025<br/>random hold-out 80/20: comparison only"]
    S --> A["Experiment A · 03_data_modelling_A<br/>weather only: A0, A1 (+ proxy), A2 (7 sites)"]
    S --> B["Experiment B · 03_data_modelling_B<br/>weather + calendar: B0, B1 (+ proxy)"]
    A -- "metrics_A.csv" --> B
    A --> E["Evaluate · src/metrics.py<br/>MAE, RMSE, R², bias, trough and ramp error"]
    B --> E
    E --> X["Export<br/>data/predictions · figures/modelling"]
    X --> D["Streamlit dashboard · app/<br/>The Duck · Data · Forecast · Evaluation · Limits"]
```


# 5. Evaluation


> ⚠️ **Deliverable - 10.12.2026:** Discuss your results in the light of the project goals.

- Notebook to run the evaluation: [04_evaluation.ipynb](notebooks/04_evaluation.ipynb) – run after `03_data_modelling_B`. Reusable code: [src/evaluation.py](src/evaluation.py) (bootstrap, rolling-origin backtest, proxy-window check, recalibration, weather-error simulation).

- All visualizations can be found in `figures/eval`.

**How we evaluate.** We follow IBM's practices for [model evaluation](https://www.ibm.com/think/topics/model-evaluation), adapted to a forecast over time: (1) test only on data the model has never seen – a chronological hold-out with training on 2021–2024 and testing on all 8,760 hours of 2025; (2) use several metrics and choose them by the cost of errors – MAE for the typical miss, RMSE and high percentiles for the large misses that decide how much flexibility must be held, the bias at summer midday for systematic errors, and trough and ramp errors for the duck itself; (3) replace k-fold cross-validation by its time-series version, a rolling-origin backtest over three test years. As asked by CRISP-DM, we report effect sizes with 95 % confidence intervals (block bootstrap over the weeks of 2025) and check six success criteria derived from our goals.

## Results
*List major results. Results often come in the form of evaluation metrics.  A short introduction can be found [here](https://www.ibm.com/think/topics/model-evaluation).*

**Test year 2025 (chronological hold-out, MW)**

| Model | MAE | RMSE | R² | nMAE | Skill vs baseline | Bias summer midday | Trough error | Ramp error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline · same hour last week | 707 | 997 | 0.50 | 10 % | – | −1 | 1,204 | 1,182 |
| A1 · weather + proxy | 773 | 935 | 0.56 | 11 % | −9 % | −656 | 759 | 586 |
| B0 · weather + calendar | 562 | 742 | 0.73 | 8 % | 21 % | +802 | 1,136 | 1,330 |
| **B1 · weather + calendar + proxy (main model)** | **503** | **665** | **0.78** | **7 %** | **29 %** | **−696** | **726** | **557** |
| *B1+R · B1 + recalibration (evaluation check)* | *421* | *550* | *0.85* | *6 %* | *40 %* | *−32* | *506* | *585* |

nMAE = MAE in % of the mean residual load of 2025 (6,803 MW). Skill = 1 − MAE(model) / MAE(baseline). Summer midday = April–September, 11:00–15:59; trough and ramp errors are measured day by day from April to September.

1. **B1 beats the baseline clearly and not by chance.** It lowers the MAE by 29 % and the RMSE by 33 %. The gain of 204 MW has a 95 % confidence interval of 135–277 MW (skill 21–37 %). B1 is better on 69 % of the days, and it shortens the tail of large errors: in 90 % of hours it misses by less than 1,080 MW, the baseline by less than 1,616 MW (`bootstrap_ci.png`, `error_distribution.png`).
2. **B1 sees the duck.** Compared with the baseline, it lowers the day-by-day trough error by 40 % and the ramp error by 53 %, and it places the trough within one hour on 64 % of days (baseline 52 %). Its forecast troughs and ramps correlate with the actual ones (0.77 and 0.78); the baseline's do not (about 0). The average summer ramp was 3,022 MW; B1 misses it by 18 % (`daily_duck_2025.png`).
3. **B1 has a systematic error at summer midday.** It forecasts the belly of the duck about 700 MW too deep, up to −1,460 MW in July at 15:00. In July and August, this makes B1 less accurate than the baseline (MAE 742 vs 650 and 669 vs 571 MW). At night, B1 is too high by about 170–390 MW (`error_over_time_2025.png`, `bias_hour_month_B1.png`).
4. **Backtest over three test years.** B1 beats the baseline on MAE in 2023, 2024 and 2025 (skill 11 %, 30 %, 29 %). On the duck, it beats the baseline only from three training years on. Trained on 2021–2022, the PV capacity proxy varied too little to be separated from radiation (coefficient −0.24 instead of −0.95), and B1 forecast the summer middays of 2023 about 640 MW too high (`backtest_by_year.png`).
5. **The proxy window is not a lucky choice.** Windows of 14 to 56 days give an MAE between 502 and 510 MW; only 112 days are clearly worse (531 MW) (`proxy_window.png`).
6. **Weather-forecast errors (simulation).** Day-level temperature errors hardly matter (+36 MW MAE at a temperature error of 2.4 °C). With simulated radiation errors, B1 keeps its MAE advantage up to a radiation error of about 42 % (rMAE), but loses its advantage on the trough and ramp at about 24–26 %. As a reference, day-ahead forecasts at single Swiss stations reached about 27 % (Lorenz et al., 2009); our seven-site average should be more accurate (`weather_sensitivity.png`).
7. **The midday bias can be reduced – but not with a block indicator.** A dummy for the two blocks with the other load definition (learned from January–August 2023) makes 2025 worse (MAE 553 MW, midday bias +611 MW). A recalibration on recent errors (per hour of the day, mean error of the last 28 days, at least 48 hours old) lowers the MAE to 421 MW (gain 81 MW, 95 % CI 46–119 MW) and the midday bias to −32 MW, and it also lowers the MAE in 2023 and 2024. Trade-off: the ramp error rises slightly (557 → 585 MW in 2025) (`midday_bias_fixes.png`).

## Interpretation
*Interpret results in the light of the problem statement. Could you solve the problem? An important issue in the interpretation is practical applicability. Is your solution generalizable?*

**Success criteria**

| | Criterion | Result | Met? |
|---|---|---|---|
| S1 | lower MAE and RMSE than the baseline in 2025 | −29 % and −33 % | ✅ |
| S2 | advantage larger than chance | 204 MW, 95 % CI 135–277 MW | ✅ |
| S3 | duck reproduced better than the baseline | trough error −40 %, ramp error −53 %, trough hour ±1 h on 64 % vs 52 % of days | ✅ (2025) |
| S4 | no large systematic error at summer midday | −696 MW; −32 MW with recalibration | ❌ for B1, fixable |
| S5 | advantage holds in other years | MAE: every year; duck: only with ≥ 3 training years | ⚠️ partly |
| S6 | advantage survives weather-forecast errors | simulated: MAE up to ~42 % rMAE, duck up to ~25 % | ⚠️ open |

**Could we solve the problem?** Largely yes. The problem statement asked for a day-ahead forecast of the Swiss residual load that captures the weather-driven midday trough and evening ramp. B1 does this clearly better than the rule a planner could use without a model: it is 29 % more accurate over all hours, cuts the day-by-day errors of the trough and the ramp by 40 % and 53 % and knows which days will bring a deep trough and a steep ramp. Two things keep the answer from a plain yes. First, the level of the trough is about 700 MW too deep in summer 2025. The solar side of the model is right; the error comes from a change in the Energy-Charts load series that the training years cannot teach. Second, all numbers use observed weather and are therefore an upper bound for the accuracy of a real day-ahead forecast.

**Practical applicability.** B1 supports *national* planning of flexibility – storage, flexible generation and imports – for the next day; it does not support local congestion management. It is useful for the *shape and timing* of tomorrow's duck: on sunny days it signals a deep trough and a steep evening ramp, and it forecasts the ramp within about 18 % of its size. Its *level* at summer midday should not be used as it is: a planner would prepare for about 550–700 MW too much midday flexibility. The recalibrated version B1+R removes most of this bias with information available at forecast time. A planner who sizes flexibility against forecast errors would need roughly a third less margin with B1 than with the baseline (P90 error 1,080 vs 1,616 MW). Statistically significant is not automatically important, but here the gain is large in practical terms: 204 MW is about 3 % of the mean residual load and about 7 % of an average summer evening ramp. All inputs are available at noon on the day before, training takes seconds, and every coefficient can be read in MW. We did not compare B1 with the professional TSO forecast, which would be the harder benchmark.

**Is the solution generalizable?**
- *Over time:* yes for all hours – B1 beats the baseline in each of three test years. For the duck, the capacity proxy needs a training period with noticeable PV growth (here at least three years).
- *Over design choices:* yes – the results are stable for proxy windows between two and eight weeks.
- *Into a future with more PV:* partly. The proxy follows new PV capacity automatically, but changes on the load side (heat pumps, electric cars, batteries, self-consumption or a changed data definition) are not in the model and appear as a bias, as in 2025. Recalibration is the simple guard against them.
- *To other countries or regions:* the method, not the model. Calendar features, a capacity proxy and a linear regression can be rebuilt wherever hourly load, solar and weather data exist; the Swiss coefficients cannot be transferred. This was not tested.

**Decision (CRISP-DM).** *Go ahead* with B1 as the main model of the dashboard and report, shown together with its midday bias and the perfect-weather caveat. *Iterate* before any practical use: add the recalibration to the forecast pipeline and repeat the evaluation with archived weather forecasts. *Clarify* the definition of the Swiss load series in January–August 2023 and 2025 with Energy-Charts.

## Limitations
*Describe weaknesses of your approach or the underlying data.*

**Data**
- **Changing load series.** In January–August 2023 and in 2025, the Energy-Charts load runs one hour early and reacts differently to sunshine. We corrected the timing based on our own analysis (not confirmed by Energy-Charts); the different definition cannot be corrected with our data. The whole test year lies in such a block, so part of the measured error is a data artefact. The failed block indicator shows that the 2023 block cannot teach the 2025 behaviour.
- **Perfect weather.** All models use observed weather. The weather-error simulation assumes a simple structure (one normally distributed factor per day) and no retraining on forecasts; real forecast errors (fog, convection, snow) look different.
- **Seven points for one country.** Weather is the equal-weight mean of seven cities, not weighted by PV capacity, and without mountain sites.
- **Hidden solar.** PV consumed behind the meter does not appear in the load; wind is not subtracted from the residual load.

**Method**
- **One daily profile per day type.** The linear model uses the same hour-of-day effect in January and July, which explains part of the night-time over-forecast and the seasonal error patterns. Interactions or non-linear models could help, at the cost of transparency.
- **Lagging proxy.** The capacity proxy averages 28 days and is two days old; it misses snow on panels and sudden changes, and it needs several years of PV growth in the training data.
- **Weak benchmark.** The previous-week baseline is a fair minimum, but we did not compare with operational forecasts.
- **Recalibration after the fact.** B1+R was designed in the evaluation phase. Its window was fixed in advance and it helps in all three test years, but it was not part of the model selection.

**Evaluation**
- **Few test years.** One main test year and two backtest years, each with its own weather and data issues. The bootstrap intervals describe the variation between the weeks of 2025, not between years, and treat weeks as exchangeable.
- **Fixed duck windows.** Trough (10:00–16:59) and ramp (peak 17:00–22:59) use fixed windows. On cloudy days without a real dip, the trough lies at the edge of the window (41 of 183 days at 10:00), and the metrics describe these days less well.
- **Hourly resolution.** Ramps within the hour, relevant for balancing, are not covered.

*Source for the weather-error reference:* Lorenz, E., Remund, J., Müller, S. C., et al. (2009). [Benchmarking of different approaches to forecast solar irradiance](https://iea-stshc.org/Data/Sites/1/publications/24th_EU_PVSEC_5BV%202%2050_lorenz_final.pdf). 24th European Photovoltaic Solar Energy Conference.

---

# 6. Sustainable Development Goals

> ⚠️ **Deliverable - 17.12.2026:** Describe your results in the light of sustainability.

*The United Nations distinguishes 17 Sustainable Development Goals ([link](https://sdgs.un.org/goals)). Put the results of your project in relation to at least one of these goals. A four-sentence description is sufficient.*

**SDG 7 – Affordable and Clean Energy (direct).** From 2021 to 2025, the growth of Swiss solar power
roughly tripled the evening ramp that other power sources must cover on an average summer day, so a
higher share of renewable energy ([target 7.2](https://sdgs.un.org/goals/goal7)) requires scheduling
storage, flexible generation and imports a day ahead. Our regression model B1 could help with this:
on the unseen year 2025, its mean absolute error was 29 % lower than that of a previous-week baseline
(trough error −40 %, ramp error −53 %), and the safety margin for forecast errors would shrink by
about a third.

**SDG 9 – Industry, Innovation and Infrastructure (indirect).** With B1, a safety margin of 1,080 MW
would cover the forecast error in 90 % of hours (baseline: 1,616 MW), so existing infrastructure such as
storage, power plants and cross-border lines could be used more efficiently
([target 9.4](https://sdgs.un.org/goals/goal9)), but our national model cannot show where the grid itself
is overloaded.
 
**SDG 11 – Sustainable Cities and Communities (indirect).** With
[98 % of Swiss solar systems on rooftops](https://www.swissolar.ch/02_markt-politik/solarmonitor-schweiz/2025/ssr-solarmonitor-2025-final.pdf),
a local version of our forecast could help cities and communities shift flexible demand, such as
electric-car charging, to sunny hours and lower their environmental impact
([target 11.6](https://sdgs.un.org/goals/goal11)), but so far our model only covers Switzerland as a whole.
 
**Limits.** These benefits are potential, not proven: we did not calculate emission savings, we tested
with observed instead of forecast weather, B1 forecasts summer middays about 700 MW too low, and a
forecast alone does not decide whether hydropower, batteries or fossil imports cover the evening ramp.