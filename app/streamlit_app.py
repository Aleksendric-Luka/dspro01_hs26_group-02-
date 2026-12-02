"""The Duck Curve Forecaster – Streamlit dashboard.

Start from the repository root:  streamlit run app/streamlit_app.py
"""

import streamlit as st

import app_data as data

st.set_page_config(page_title="The Duck Curve Forecaster", page_icon=":material/solar_power:", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 2.2rem; max-width: 1250px;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
.lead {font-size: 1.15rem; line-height: 1.55; color: #2B2B2B;}
.leitmotiv {border-left: 4px solid #1F6FEB; padding: 0.6rem 1rem; background: #F5F8FE; font-size: 1.08rem;}
.small-note {color: #6B6B6B; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

missing = data.missing_files()
if missing:
    st.error("Some exported files are missing. Run the notebooks in this order: "
             "01 → 02 energy → 02 weather → 02 merge → 03 A → 03 B.")
    st.code("\n".join(missing))
    st.stop()

pages = [
    st.Page("views/duck.py", title="The Duck", icon=":material/show_chart:", default=True),
    st.Page("views/data_story.py", title="Data", icon=":material/database:"),
    st.Page("views/forecast.py", title="Forecast", icon=":material/wb_sunny:"),
    st.Page("views/evaluation.py", title="Evaluation", icon=":material/fact_check:"),
    st.Page("views/limits.py", title="Limits & Outlook", icon=":material/explore:"),
]
st.navigation(pages, position="top").run()
