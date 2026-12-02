import streamlit as st

import app_data as data

st.title("Limits & Outlook")
st.markdown('<p class="lead">What the numbers on the other pages can and cannot claim – and what we test next.</p>',
            unsafe_allow_html=True)

scores = data.table("metrics_all.csv")
chrono = scores[scores["split"] == "chronological"].set_index("model")

left, right = st.columns(2)
with left:
    st.subheader("Limits")
    with st.container(border=True):
        st.markdown("**Perfect weather.** The models use observed weather. A real day-ahead forecast would use a "
                    "weather forecast, so real errors are larger. Our results are an upper bound for accuracy.")
    with st.container(border=True):
        st.markdown(f"**The load series changes.** Energy-Charts' Swiss load runs one hour early in Jan–Aug 2023 "
                    f"and 2025 (corrected) and reacts differently to sunshine in these blocks (not correctable). "
                    f"B1 therefore forecasts summer middays about {abs(chrono.loc['B', 'bias_summer_midday']):,.0f} MW too low.")
    with st.container(border=True):
        st.markdown("**One country, seven points.** Switzerland is forecast as a whole, with equal weights for "
                    f"seven weather sites. Site-level radiation improved the weather-only model by only "
                    f"{chrono.loc['A', 'MAE'] - chrono.loc['A_sites', 'MAE']:,.0f} MW.")
    with st.container(border=True):
        st.markdown("**One test year, one model family.** 2025 is a single year with its own weather. A linear "
                    "model is transparent but cannot capture every interaction, e.g. between weekday and season.")

with right:
    st.subheader("Next steps")
    with st.container(border=True):
        st.markdown("**Weather forecasts instead of observations** – Open-Meteo's Previous Runs API offers archived "
                    "forecasts. The gap to the perfect-weather result shows the price of real forecasting.")
    with st.container(border=True):
        st.markdown("**Clarify the load definition** with Energy-Charts. If confirmed, mark the two blocks with an "
                    "indicator that the model can learn from the 2023 block.")
    with st.container(border=True):
        st.markdown("**Robustness of the capacity proxy** – window lengths of 14, 28 and 56 days.")
    with st.container(border=True):
        st.markdown("**Why it matters (SDG 7).** Better residual-load forecasts help to integrate more solar power "
                    "into the grid: storage and flexible generation can be planned for the evening ramp.")
