from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import app_data as data
from app_data import COLORS, MONTHS, config

st.title("Evaluation")
st.markdown('<p class="lead">Two experiments, one honest test. <b>A</b> uses weather only, <b>B</b> adds the '
            "calendar. Both are trained on 2021–2024 and tested on the unseen year 2025 "
            "(chronological hold-out).</p>", unsafe_allow_html=True)


def html_table(frame: pd.DataFrame, formats: dict, left_columns=(), highlight=None) -> str:
    """Static table with centred header and values; the row labels stay left-aligned.

    st.dataframe cannot centre its header, so the two tables of this page are drawn as HTML.
    """
    css = """<style>
    .eval-table {width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.875rem;
                 border: 1px solid rgba(49, 51, 63, 0.12); border-radius: 0.5rem; overflow: hidden;}
    .eval-table th, .eval-table td {padding: 0.45rem 0.75rem; border-bottom: 1px solid rgba(49, 51, 63, 0.08);
                                    border-right: 1px solid rgba(49, 51, 63, 0.08); text-align: center;}
    .eval-table thead th {background: #F7F8FA; color: #6B6B6B; font-weight: 400;}
    .eval-table tbody th {text-align: left; color: #6B6B6B; font-weight: 400; white-space: nowrap;}
    .eval-table td.left {text-align: left;}
    .eval-table tr.highlight td {background: #EEF4FE; font-weight: 700;}
    .eval-table tr.highlight th {background: #EEF4FE;}
    .eval-table tr:last-child th, .eval-table tr:last-child td {border-bottom: none;}
    .eval-table th:last-child, .eval-table td:last-child {border-right: none;}
    </style>"""
    head = "".join(f"<th>{escape(str(column))}</th>" for column in frame.columns)
    rows = []
    for label, row in frame.iterrows():
        cells = []
        for column in frame.columns:
            value = row[column]
            text = formats[column].format(value) if column in formats else str(value)
            css_class = ' class="left"' if column in left_columns else ""
            cells.append(f"<td{css_class}>{escape(text)}</td>")
        row_class = ' class="highlight"' if highlight and highlight(str(label)) else ""
        rows.append(f"<tr{row_class}><th>{escape(str(label))}</th>{''.join(cells)}</tr>")
    return (f'{css}<table class="eval-table"><thead><tr><th></th>{head}</tr></thead>'
            f"<tbody>{''.join(rows)}</tbody></table>")


scores = data.table("metrics_all.csv")
order = ["baseline", "A_no_proxy", "A", "A_sites", "B_no_proxy", "B"]

# ---------------------------------------------------------------- Metric table
split = st.segmented_control("Test set", ["chronological", "random", "random_2025"], default="chronological",
                             format_func=lambda s: config.SPLIT_LABELS[s], key="eval_split") or "chronological"
view = scores[scores["split"] == split].set_index("model").loc[order]
columns = {"MAE": "MAE (MW)", "RMSE": "RMSE (MW)", "R2": "R²", "MAE_summer_midday": "MAE summer midday",
           "bias_summer_midday": "Bias summer midday", "MAE_evening": "MAE evening"}
if split == "chronological":
    columns |= {"trough_MAE": "Trough error", "ramp_MAE": "Ramp error"}
shown = view[list(columns)].rename(columns=columns)
shown.index = [config.MODEL_LABELS[m] for m in shown.index]
st.html(html_table(shown, {c: "{:.2f}" if c == "R²" else "{:,.0f}" for c in shown.columns},
                   highlight=lambda label: label.startswith("B1")))
st.caption("All errors in MW. Bias = forecast − actual (negative: forecast too low). Summer midday = April–September, "
           "11:00–15:59; evening = 17:00–21:59. Trough and ramp errors are measured day by day, April–September.")
if split != "chronological":
    st.warning("**This split flatters the models.** Test hours lie between training hours of the same days, and "
               "about 80 % of 2025 is part of the training data. The model learns the 2025 solar and load level it "
               "should be forecasting – the drift at midday disappears from the numbers.", icon=":material/warning:")

# ---------------------------------------------------------------- MAE comparison
left, right = st.columns(2)
with left:
    mae = scores[scores["split"] == "chronological"].set_index("model").loc[order[::-1], "MAE"]
    fig = go.Figure(go.Bar(
        x=mae.values, y=[config.MODEL_LABELS[m] for m in mae.index], orientation="h",
        marker_color=[config.SERIES_STYLE.get(m, {"color": COLORS["weather"]})["color"] for m in mae.index],
        text=[data.fmt(v) for v in mae.values], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:,.0f} MW<extra></extra>"))
    data.style_figure(fig, height=360, title="Mean absolute error in 2025 (lower is better)")
    fig.update_xaxes(title="MW", range=[0, mae.max() * 1.2])
    st.plotly_chart(fig, width="stretch")
with right:
    pivot = scores.pivot(index="model", columns="split", values="MAE").loc[order[::-1]]
    short = {"baseline": "Baseline", "A_no_proxy": "A0", "A": "A1", "A_sites": "A2", "B_no_proxy": "B0", "B": "B1"}
    fig = go.Figure()
    for model in pivot.index:
        color = config.SERIES_STYLE[model]["color"]
        y = [short[model]] * 2
        fig.add_trace(go.Scatter(x=[pivot.loc[model, "random"], pivot.loc[model, "chronological"]], y=y,
                                 mode="lines", line={"color": COLORS["grid"], "width": 4}, showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[pivot.loc[model, "chronological"]], y=y[:1], mode="markers", showlegend=False,
                                 marker={"size": 12, "color": color},
                                 hovertemplate="chronological hold-out: %{x:,.0f} MW<extra></extra>"))
        fig.add_trace(go.Scatter(x=[pivot.loc[model, "random"]], y=y[:1], mode="markers", showlegend=False,
                                 marker={"size": 12, "color": "white", "line": {"color": color, "width": 2.5}},
                                 hovertemplate="random hold-out: %{x:,.0f} MW<extra></extra>"))
    for name, marker in [("Chronological hold-out (test 2025)", {"color": COLORS["actual"]}),
                         ("Random hold-out (80/20)", {"color": "white", "line": {"color": COLORS["actual"], "width": 2.5}})]:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name, marker={"size": 12} | marker))
    data.style_figure(fig, height=360, title="The random split makes every model look better")
    fig.update_xaxes(title="MAE (MW)")
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- Where errors are
st.subheader("Where B1 is wrong")
hours = data.predictions()
error = hours["B"] - hours["actual"]
grid = error.groupby([hours["hour"], hours["month"]]).mean().unstack("month")
limit = float(np.nanmax(np.abs(grid.to_numpy())))
left, right = st.columns([1.25, 1])
with left:
    fig = go.Figure(go.Heatmap(
        z=grid.to_numpy(), x=MONTHS, y=grid.index, zmid=0, zmin=-limit, zmax=limit,
        colorscale=[[0, COLORS["forecast"]], [0.5, "#F2F2F2"], [1, COLORS["no_proxy"]]],
        colorbar={"title": "MW", "thickness": 12},
        hovertemplate="%{x}, %{y}:00 · mean error %{z:,.0f} MW<extra></extra>"))
    data.style_figure(fig, height=460, title="Mean error of B1 by hour and month, 2025 (blue: forecast too low)")
    fig.update_yaxes(title="Hour of day", autorange="reversed", dtick=3)
    st.plotly_chart(fig, width="stretch")
with right:
    models = st.multiselect("Models", order, default=["baseline", "B_no_proxy", "B"],
                            format_func=lambda m: config.MODEL_LABELS[m])
    statistic = st.segmented_control("Show", ["Bias", "Mean absolute error"], default="Bias") or "Bias"
    summer = hours[hours["month"].between(*config.DUCK_MONTHS)]
    fig = go.Figure()
    for model in models:
        err = summer[model] - summer["actual"]
        values = (err if statistic == "Bias" else err.abs()).groupby(summer["hour"]).mean()
        data.add_line(fig, values.index, values.values, model)
    if statistic == "Bias":
        fig.add_hline(y=0, line_color=COLORS["actual"], line_width=1)
    data.style_figure(fig, height=400, title=f"{statistic} by hour, April–September 2025")
    fig.update_layout(legend={"orientation": "h", "yanchor": "top", "y": -0.15, "x": 0})
    data.hour_axis(fig)
    fig.update_yaxes(title="MW")
    st.plotly_chart(fig, width="stretch")

solar_check = data.table("proxy_solar_check.csv").set_index("Solar estimate")["Bias (MW)"]
windows = data.table("load_by_window.csv").set_index("Year")["Midday 11–16 h"]
st.info(f"**Why is B1 too low at midday?** The solar side is right: the capacity proxy estimates 2025 summer midday "
        f"solar within about {abs(solar_check['Capacity proxy']):,.0f} MW. But the midday load on summer working days "
        f"rose by about {windows[2025] - windows[2024]:,.0f} MW in 2025 – in the same months in which the load data "
        "also runs one hour early. This points to a different definition of the load series, which the model cannot "
        "learn from 2021–2024 (see **Data**, tab 4).", icon=":material/lightbulb:")

# ---------------------------------------------------------------- Coefficients
st.subheader("What B1 learned")
coefficients = data.table("coefficients_B.csv")
b1 = coefficients[coefficients["model"] == "B"].set_index("feature")["coefficient"]
left, right = st.columns([1.6, 1])
with left:
    fig = go.Figure()
    for daytype, dash, name in [("work", "solid", "Working day"), ("off", "dash", "Weekend / holiday")]:
        values = [b1.get(f"hour_{h:02d}_{daytype}", 0.0) for h in range(24)]
        fig.add_trace(go.Scatter(x=list(range(24)), y=values, name=name, mode="lines+markers",
                                 line={"color": COLORS["forecast"], "dash": dash, "width": 2.2}, marker={"size": 5},
                                 hovertemplate=name + ": %{y:+,.0f} MW<extra></extra>"))
    fig.add_hline(y=0, line_color=COLORS["actual"], line_width=1)
    data.style_figure(fig, height=360, title="Daily routine learned from the calendar (vs 00:00 on a working day)")
    data.hour_axis(fig)
    fig.update_yaxes(title="Effect on residual load (MW)")
    st.plotly_chart(fig, width="stretch")
with right:
    weather = pd.DataFrame({
        "Coefficient": [b1["solar_proxy"], b1["temperature_2m"], b1["temperature_2m_sq"], b1["shortwave_radiation"]],
        "Meaning": ["MW per MW of expected solar", "MW per °C", "MW per °C²", "MW per W/m²"],
    }, index=["solar_proxy", "temperature", "temperature²", "radiation"])
    st.html(html_table(weather, {"Coefficient": "{:.2f}"}, left_columns=["Meaning"]))
    st.markdown(f"Each MW of expected solar lowers the residual load by **{-b1['solar_proxy']:.2f} MW** – almost "
                "exactly what `residual load = load − solar` predicts. The model found this on its own.")
