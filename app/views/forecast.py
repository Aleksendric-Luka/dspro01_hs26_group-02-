import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import app_data as data
from app_data import COLORS, config

st.title("Forecast for a day in 2025")
st.markdown('<p class="lead">Every day of 2025 was unseen during training. Pick a day and compare the day-ahead '
            "forecast with what actually happened.</p>", unsafe_allow_html=True)

hours = data.predictions()
days = data.daily_summary()
complete = days[days["hours"] == 24]
summer = complete[complete["month"].between(*config.DUCK_MONTHS)]
summer_work = summer[summer["is_offday"] == 0]
workdays = complete[complete["is_offday"] == 0]
typical = (summer_work["mae_B"] - summer_work["mae_B"].median()).abs().idxmin()
picks = {
    "Typical summer day": typical,
    "Sunniest working day": workdays["radiation"].idxmax(),
    "Best forecast": summer["mae_B"].idxmin(),
    "Worst forecast": complete["mae_B"].idxmax(),
    "Cloudy summer day": summer_work["radiation"].idxmin(),
}

if "forecast_day" not in st.session_state:
    st.session_state.forecast_day = picks["Typical summer day"].date()


def apply_pick():
    choice = st.session_state.get("forecast_pick")
    if choice:
        st.session_state.forecast_day = picks[choice].date()


c1, c2 = st.columns([3, 1.1], vertical_alignment="bottom")
c1.pills("Quick picks", list(picks), key="forecast_pick", on_change=apply_pick)
c2.date_input("Day", key="forecast_day", min_value=days.index.min().date(), max_value=days.index.max().date(),
              format="DD.MM.YYYY")

day = pd.Timestamp(st.session_state.forecast_day)
selected = hours[hours["date"] == day].copy()
previous_week = day - pd.Timedelta(days=7)

o1, o2, o3 = st.columns([1, 1, 1.4])
show_a = o1.toggle("Weather-only model (A1)", value=False)
show_b0 = o2.toggle("Without capacity proxy (B0)", value=False)
extra_pv = o3.slider("What if PV capacity were higher?", 0, 50, 0, step=5, format="+%d %%",
                     help="Scales the capacity proxy of B1. Uses the learned effect of expected solar on residual load.")

coefficient = data.proxy_coefficient()
selected["B_whatif"] = selected["B"] + coefficient * selected["solar_proxy"] * extra_pv / 100

# ---------------------------------------------------------------- Chart
x = selected["timestamp"]
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.74, 0.26], vertical_spacing=0.06)
data.add_line(fig, x, selected["actual"], "actual", row=1, col=1)
data.add_line(fig, x, selected["baseline"], "baseline", row=1, col=1)
if show_a:
    data.add_line(fig, x, selected["A"], "A", row=1, col=1)
if show_b0:
    data.add_line(fig, x, selected["B_no_proxy"], "B_no_proxy", row=1, col=1)
data.add_line(fig, x, selected["B"], "B", row=1, col=1)
if extra_pv:
    data.add_line(fig, x, selected["B_whatif"], "B", row=1, col=1, display_name=f"B1 with +{extra_pv} % PV",
                  dash="dot", width=2)

fig.add_trace(go.Bar(x=x, y=selected["shortwave_radiation"], name="Radiation", marker_color=COLORS["solar"],
                     showlegend=False, hovertemplate="Radiation: %{y:.0f} W/m²<extra></extra>"), row=2, col=1)

has_duck = selected["month"].iloc[0] in range(config.DUCK_MONTHS[0], config.DUCK_MONTHS[1] + 1)


def shape(column: str) -> dict:
    profile = selected.set_index("hour")[column]
    return data.duck_shape(profile)


actual_shape, forecast_shape = shape("actual"), shape("B")
for name, shp, color, ay in [("actual", actual_shape, COLORS["actual"], 36), ("forecast", forecast_shape, COLORS["forecast"], -36)]:
    t = selected.loc[selected["hour"] == shp["trough_hour"], "timestamp"].iloc[0]
    fig.add_annotation(x=t, y=shp["trough"], text=f"{name} trough", showarrow=True, arrowhead=2, ax=0, ay=ay,
                       font={"color": color, "size": 11}, arrowcolor=color, row=1, col=1)

data.style_figure(fig, height=560)
fig.update_layout(hovermode="x unified")
fig.update_yaxes(title="Residual load (MW)", row=1, col=1)
fig.update_yaxes(title="W/m²", row=2, col=1)
fig.update_xaxes(tickformat="%H:%M", dtick=3 * 3600 * 1000, row=2, col=1)
st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- Day KPIs
error_b = (selected["B"] - selected["actual"]).abs().mean()
error_base = (selected["baseline"] - selected["actual"]).abs().mean()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Midday trough · forecast", data.fmt(forecast_shape["trough"]),
          f"{forecast_shape['trough'] - actual_shape['trough']:+,.0f} MW vs actual".replace(",", "'"),
          delta_color="off", border=True)
k2.metric("Trough hour · forecast", f"{forecast_shape['trough_hour']:02d}:00",
          f"actual {actual_shape['trough_hour']:02d}:00", delta_color="off", delta_arrow="off", border=True)
k3.metric("Evening ramp · forecast", data.fmt(forecast_shape["ramp"]),
          f"{forecast_shape['ramp'] - actual_shape['ramp']:+,.0f} MW vs actual".replace(",", "'"),
          delta_color="off", border=True)
k4.metric("Mean error this day · B1", data.fmt(error_b),
          f"{error_b - error_base:+,.0f} MW vs baseline".replace(",", "'"), delta_color="inverse", border=True)
if not has_duck:
    st.caption("Outside April–September the duck is shallow; trough and ramp are less meaningful.")

# ---------------------------------------------------------------- What the model knew
weekday = day.day_name()
daytype = "public holiday" if selected["is_holiday"].iloc[0] else ("weekend" if selected["weekday"].iloc[0] >= 5 else "working day")
with st.container(border=True):
    st.markdown("**What the model knew at noon on the day before**")
    w1, w2, w3, w4 = st.columns(4)
    w1.markdown(f"**Calendar**  \n{weekday}, {day:%d.%m.%Y} · {daytype}")
    w2.markdown(f"**Weather**  \n{selected['temperature_2m'].min():.0f} to {selected['temperature_2m'].max():.0f} °C · "
                f"{selected['shortwave_radiation'].sum() / 1000:.1f} kWh/m² sunshine")
    w3.markdown(f"**PV capacity proxy**  \n{selected['pv_factor'].mean():.2f} MW per W/m² "
                "(28 days, ending 48 h before)")
    w4.markdown(f"**Baseline**  \nresidual load of {previous_week:%a %d.%m.}, same hours")
    st.caption("The weather inputs are observed values, i.e. a perfect weather forecast. A real day-ahead forecast "
               "would use a weather forecast and be less accurate.")
