import plotly.graph_objects as go
import streamlit as st

import app_data as data
from app_data import COLORS, config

st.title("The Duck Curve Forecaster")
st.markdown(
    '<p class="lead">What if energy planners could anticipate tomorrow\'s midday dip and evening rise in '
    "Switzerland's residual electricity demand? We forecast the hourly <b>residual load</b> – electricity load "
    "minus solar generation – one day ahead, and show where the forecast works and where it does not.</p>",
    unsafe_allow_html=True)

# ---------------------------------------------------------------- KPIs
summer = data.yearly_duck(config.DUCK_MONTHS, "all")
first, last = summer.columns.min(), summer.columns.max()
shape_first, shape_last = data.duck_shape(summer[first]), data.duck_shape(summer[last])
capacity = data.table("capacity_by_year.csv").set_index("Year")["Solar per W/m² (MW)"]
scores = data.table("metrics_all.csv")
chrono = scores[scores["split"] == "chronological"].set_index("model")["MAE"]

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Midday trough {last}", data.fmt(shape_last["trough"]),
          f"{shape_last['trough'] - shape_first['trough']:,.0f} MW vs {first}".replace(",", "'"),
          delta_color="off", border=True, help="Lowest value of the mean April–September day, 10:00–16:59")
k2.metric(f"Evening ramp {last}", data.fmt(shape_last["ramp"]),
          f"×{shape_last['ramp'] / shape_first['ramp']:.1f} vs {first}", delta_color="off", border=True,
          help="Evening peak (17:00–22:59) minus midday trough of the mean April–September day")
k3.metric("Solar per W/m² of sunshine", f"{capacity.loc[last]:.1f} MW",
          f"×{capacity.loc[last] / capacity.loc[first]:.1f} vs {first}", delta_color="off", border=True,
          help="Solar generation divided by radiation, hours above 100 W/m²: a measure of installed PV capacity")
k4.metric("Forecast error 2025 (B1)", data.fmt(chrono["B"]),
          f"{chrono['B'] / chrono['baseline'] - 1:+.0%} vs baseline", delta_color="inverse", border=True,
          help="Mean absolute error of the main model on the unseen test year 2025")

# ---------------------------------------------------------------- Hero chart
st.subheader("The Swiss duck gets deeper every year")
c1, c2 = st.columns([1, 1])
season = c1.segmented_control("Season", ["April–September", "October–March", "Whole year"],
                              default="April–September", key="duck_season")
daytype = c2.segmented_control("Days", ["All days", "Working days", "Weekends & holidays"],
                               default="All days", key="duck_days")
months = {"April–September": config.DUCK_MONTHS, "October–March": (10, 3), "Whole year": None}[season or "April–September"]
kind = {"All days": "all", "Working days": "work", "Weekends & holidays": "off"}[daytype or "All days"]
profile = data.yearly_duck(months, kind)

greys = ["#C9C9C9", "#ABABAB", "#8C8C8C", "#666666"]
fig = go.Figure()
for i, year in enumerate(profile.columns):
    is_last = year == profile.columns.max()
    color = COLORS["actual"] if is_last else greys[min(i, len(greys) - 1)]
    fig.add_trace(go.Scatter(
        x=profile.index, y=profile[year], name=str(year), mode="lines",
        line={"color": color, "width": 3.4 if is_last else 1.8},
        hovertemplate=f"{year}: %{{y:,.0f}} MW<extra></extra>"))
    if year == profile.columns.min():
        fig.add_annotation(x=13, y=profile.loc[13, year], text=str(year), yanchor="bottom", showarrow=False,
                           yshift=6, font={"color": "#8C8C8C", "size": 13})

shape = data.duck_shape(profile[profile.columns.max()])
if months == config.DUCK_MONTHS or months is None:
    fig.add_annotation(x=shape["trough_hour"], y=shape["trough"], text=f"<b>{profile.columns.max()}</b> trough {data.fmt(shape['trough'])}",
                       showarrow=True, arrowhead=2, ax=0, ay=40, font={"size": 12})
    fig.add_shape(type="line", x0=shape["peak_hour"] + 0.6, x1=shape["peak_hour"] + 0.6,
                  y0=shape["trough"], y1=shape["peak"], line={"color": COLORS["forecast"], "width": 2})
    fig.add_annotation(x=shape["peak_hour"] + 0.6, y=(shape["trough"] + shape["peak"]) / 2,
                       text=f"evening ramp<br>{data.fmt(shape['ramp'])}", showarrow=False, xanchor="left",
                       xshift=6, font={"color": COLORS["forecast"], "size": 12})
data.style_figure(fig, height=460)
data.hour_axis(fig, title="Hour of day (Swiss local time)", range=[-0.3, 24.2])
fig.update_yaxes(title="Mean residual load (MW)")
fig.update_layout(showlegend=False, hovermode="x unified")
st.plotly_chart(fig, width="stretch")
st.caption("Mean residual load by hour; grey lines from light to dark: 2021–2024. Residual load = load − solar; "
           "Switzerland; data: Energy-Charts (Fraunhofer ISE), load timing corrected.")

# ---------------------------------------------------------------- Story
st.markdown(
    '<div class="leitmotiv">The Swiss duck grows faster than the past can teach a model. '
    "To see tomorrow's duck, a forecaster has to model the growth of solar power.</div>",
    unsafe_allow_html=True)
st.space("small")
s1, s2, s3 = st.columns(3)
with s1:
    st.markdown("**1 · The problem**")
    st.markdown(f"PV capacity grew about {capacity.loc[last] / capacity.loc[first]:.1f}× since {first}. "
                "The midday trough sinks, the evening ramp steepens – and planners need to know tomorrow's shape today.")
with s2:
    st.markdown("**2 · The trap**")
    st.markdown("A model trained on 2021–2024 expects the solar output of the past. On sunny days of 2025 it "
                "forecasts far too much residual load at midday.")
with s3:
    st.markdown("**3 · Our forecaster**")
    st.markdown("A transparent linear regression with weather, calendar and a **PV capacity proxy** that follows "
                "the growth of solar – tested honestly on the unseen year 2025.")
st.caption("Next: **Data** shows where the numbers come from, **Forecast** lets you explore single days of 2025, "
           "**Evaluation** compares all models.")
