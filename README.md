# Project Report

*The project will be structured using the CRISP-DM framework. Details about the framework can be found [here](https://www.datascience-pm.com/crisp-dm-2/). We will not conduct the deployment step. This page will serve as your project report. The current content provides a rough structure and helps you keep track of the deadlines for each deliverable. The first- and second-level headings should remain as provided in the template. All other content can be freely edited and adapted to your project.*

> [!NOTE]
> **How to read this report (update 02.12.2026):** Section 4 (Data Modeling) is the current deliverable. In sections 1–3, the original text of earlier deliverables is kept unchanged; everything added afterwards is marked as **Update (02.12.2026)**. The main reasons for the updates: the data set was extended from 2025 only to 2021–2025, and two timing issues in the raw data were found and corrected.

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
> **Update (02.12.2026) – revised pitch.** We now use five years of data and a transparent linear regression instead of a generic machine-learning model. The models currently use observed (historical) weather; archived weather forecasts will be tested in the evaluation phase.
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

- Notebook to run the evaluation: [04_evaluation.ipynb](notebooks/04_evaluation.ipynb)

- All visualizations can be found in `figures/eval`.


## Results
*List major results. Results often come in the form of evaluation metrics.  A short introduction can be found [here](https://www.ibm.com/think/topics/model-evaluation).*

## Interpretation
*Interpret results in the light of the problem statement. Could you solve the problem? An important issue in the interpretation is practical applicability. Is your solution generalizable?*

## Limitations
*Describe weaknesses of your approach or the underlying data.*

---

# 6. Sustainable Development Goals

> ⚠️ **Deliverable - 17.12.2026:** Describe your results in the light of sustainability.

*The United Nations distinguishes 17 Sustainable Development Goals ([link](https://sdgs.un.org/goals)). Put the results of your project in relation to at least one of these goals. A four-sentence description is sufficient.*
