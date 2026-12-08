import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import app_data as data
from app_data import COLORS, MONTHS, config

st.title("Data")
st.markdown('<p class="lead">Five years of hourly Swiss electricity and weather data – 43,824 hours from '
            "January 2021 to December 2025 – prepared so that every hour means the same thing in every source.</p>",
            unsafe_allow_html=True)

# ---------------------------------------------------------------- Sources
c1, c2, c3 = st.columns([1, 1, 1.1])
with c1.container(border=True):
    st.markdown("**Energy-Charts** · Fraunhofer ISE")
    st.markdown("Swiss **load** and **solar generation**, hourly, MW. Target: `residual_load = load − solar`.")
    st.caption("Public Power API, country = ch")
with c2.container(border=True):
    st.markdown("**Open-Meteo** · Historical Weather API")
    st.markdown("**Temperature** (2 m) and **shortwave radiation** for seven sites, averaged with equal weights.")
    st.caption("Reanalysis = observed weather, used as a perfect weather forecast")
with c3:
    sites = pd.DataFrame([{"lat": lat, "lon": lon, "site": name} for (lat, lon), name in config.SITES.items()])
    st.map(sites, latitude="lat", longitude="lon", size=9000, color=COLORS["forecast"], zoom=6, height=210)

# ---------------------------------------------------------------- Pipeline
st.subheader("From raw files to the forecast")
st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#F5F7FA", color="#C9C9C9", fontname="Helvetica", fontsize=11];
  edge [color="#9A9A9A"];
  e [label="Energy-Charts\\nload, solar"]; w [label="Open-Meteo\\n7 sites"];
  pe [label="02 energy\\nlocal time · coverage\\nload timing fix"];
  pw [label="02 weather\\nlocal time · radiation\\naligned to hour start"];
  m [label="02 merge\\n43,824 hours"];
  f [label="features\\ncalendar · PV capacity proxy\\nbaseline"];
  a [label="03 A\\nweather only"]; b [label="03 B\\nweather + calendar", fillcolor="#E3EDFD", color="#1F6FEB"];
  d [label="dashboard"];
  e -> pe -> m; w -> pw -> m; m -> f -> a; f -> b; a -> d; b -> d;
}
""", width="stretch")

# ---------------------------------------------------------------- Findings
st.subheader("Four things the data taught us")
tab1, tab2, tab3, tab4 = st.tabs(["1 · Solar grows fast", "2 · Radiation is stamped late",
                                  "3 · Load runs early in two blocks", "4 · Load reacts to sun in 2025"])

with tab1:
    daily = data.table("pv_factor_daily.csv")
    capacity = data.table("capacity_by_year.csv").set_index("Year")
    left, right = st.columns([2.2, 1])
    fig = go.Figure(go.Scatter(x=pd.to_datetime(daily["timestamp"], utc=True).dt.tz_convert(config.ZONE),
                               y=daily["pv_factor"], mode="lines", line={"color": COLORS["solar"], "width": 2},
                               name="pv_factor", hovertemplate="%{y:.2f} MW per W/m²<extra></extra>"))
    data.style_figure(fig, height=330, title="Capacity proxy: MW of solar per W/m² of radiation (28-day window)")
    fig.update_yaxes(title="MW per W/m²")
    left.plotly_chart(fig, width="stretch")
    with right:
        st.markdown("The same sunshine produced **"
                    f"{capacity['Index (2021 = 100)'].iloc[-1] / 100:.1f}× as much solar power** in 2025 as in 2021.")
        st.dataframe(capacity[["Solar per W/m² (MW)", "Maximum solar (MW)"]].round(1), width="stretch")
        st.caption("A model with a fixed solar relation learns the average of the past. The proxy updates it "
                   "with data that is at least 48 hours old.")

with tab2:
    frame = data.merged()
    aligned = {k: frame["solar"].corr(frame["shortwave_radiation"].shift(-k)) for k in range(-2, 3)}
    recorded = {k: frame["solar"].corr(frame["shortwave_radiation"].shift(-(k - 1))) for k in range(-2, 3)}
    left, right = st.columns([2.2, 1])
    fig = go.Figure()
    fig.add_bar(x=list(recorded), y=list(recorded.values()), name="As delivered", marker_color=COLORS["baseline"])
    fig.add_bar(x=list(aligned), y=list(aligned.values()), name="Aligned", marker_color=COLORS["solar"])
    data.style_figure(fig, height=330, title="Correlation of solar at hour t with radiation at hour t + k")
    fig.update_layout(barmode="group", bargap=0.35)
    fig.update_xaxes(title="k (hours)", tickvals=list(aligned))
    fig.update_yaxes(title="Correlation", range=[0.6, 0.95])
    left.plotly_chart(fig, width="stretch")
    right.markdown("Open-Meteo stamps radiation at the **end** of the hour it averages; Energy-Charts stamps "
                   "power at the **start**. As delivered, solar matched the radiation of the next stamp best. "
                   "We moved radiation one hour back – now both meet at k = 0, and sunshine is centred on solar noon.")

with tab3:
    check = data.timing_check()
    share = check.pivot(index="year", columns="month", values="share_raw")
    left, right = st.columns([2.2, 1])
    fig = go.Figure(go.Heatmap(
        z=share.to_numpy(), x=MONTHS, y=[str(y) for y in share.index], zmin=0, zmax=1,
        colorscale=[[0, "#F5F8FE"], [1, "#0B3D91"]], showscale=False,
        text=[[f"{v:.0%}" for v in row] for row in share.to_numpy()], texttemplate="%{text}",
        hovertemplate="%{y} %{x}: %{z:.0%} of days look one hour early<extra></extra>"))
    data.style_figure(fig, height=330, title="Share of days whose load profile looks one hour early (raw data)")
    fig.update_yaxes(autorange="reversed", separatethousands=False)
    left.plotly_chart(fig, width="stretch")
    right.markdown("In **January–August 2023** and in **all of 2025**, the Energy-Charts load runs one hour "
                   "early: morning rise, lunch dip and evening peak all come an hour too soon. Solar is not "
                   "affected. We moved the load of both blocks one hour later, so the test year follows the same "
                   "clock as the training years.")

with tab4:
    windows = data.table("load_by_window.csv").set_index("Year")
    reaction = data.table("load_reaction_by_block.csv").set_index("Block")["correlation"]
    left, right = st.columns([2.2, 1])
    fig = go.Figure()
    for column, color in zip(["Night 01–05 h", "Midday 11–16 h", "Evening 18–22 h"],
                             [COLORS["baseline"], COLORS["solar"], COLORS["forecast"]]):
        fig.add_bar(x=windows.index.astype(str), y=windows[column], name=column, marker_color=color)
    data.style_figure(fig, height=330, title="Mean load on working days, April–September")
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(title="MW", range=[5000, 9200])
    left.plotly_chart(fig, width="stretch")
    with right:
        st.markdown("In 2025 the **midday** load rose by about "
                    f"{windows.loc[2025, 'Midday 11–16 h'] - windows.loc[2024, 'Midday 11–16 h']:,.0f} MW – "
                    "night and evening barely moved.")
        st.dataframe(reaction.rename("Load vs extra sunshine").round(2).to_frame(), width="stretch")
        st.caption("Normally, load drops a little when it is sunnier than usual. In exactly the two blocks with the "
                   "timing shift it rises – a hint that the load is defined differently there "
                   "(e.g. including pumped-storage pumping).")
