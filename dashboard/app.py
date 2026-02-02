import pathlib
import pandas as pd
import streamlit as st
import plotly.express as px
from src.utils import ensure_columns

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Ethiopia Financial Inclusion Forecast", layout="wide")

st.title("Forecasting Financial Inclusion in Ethiopia")

st.sidebar.header("Navigation")
page = st.sidebar.radio("Go to", ["Overview", "Trends", "Forecasts", "Inclusion Projections"])

@st.cache_data
def load_processed(name: str, required_cols: list[str] | None = None) -> pd.DataFrame:
    path = DATA_PROCESSED / name
    if not path.exists():
        st.error(f"Missing processed file: {path}")
        return pd.DataFrame()
    df = pd.read_csv(path)
    if required_cols:
        try:
            ensure_columns(df, required_cols)
        except ValueError as exc:
            st.error(str(exc))
            return pd.DataFrame()
    return df

fi_obs = load_processed(
    "fi_observations.csv",
    required_cols=["indicator_code", "value_numeric", "observation_date"],
)
fi_events = load_processed(
    "fi_events.csv",
    required_cols=["event_name", "event_date", "category"],
)
fi_forecasts = load_processed(
    "fi_forecasts.csv",
    required_cols=["indicator_code", "year", "forecast", "scenario"],
)

if page == "Overview":
    st.subheader("Key Metrics")
    if fi_obs.empty:
        st.info("Processed datasets not found. Run notebooks to generate outputs in data/processed.")
    else:
        latest = fi_obs.sort_values("observation_date").groupby("indicator_code").tail(1)
        cols = st.columns(3)
        with cols[0]:
            acc = latest.loc[latest["indicator_code"] == "ACC_OWNERSHIP", "value_numeric"]
            st.metric("Account Ownership", f"{acc.iloc[0]:.1f}%" if not acc.empty else "N/A")
        with cols[1]:
            usage = latest.loc[latest["indicator_code"] == "USG_DIGITAL_PAYMENT", "value_numeric"]
            st.metric("Digital Payments", f"{usage.iloc[0]:.1f}%" if not usage.empty else "N/A")
        with cols[2]:
            mm = latest.loc[latest["indicator_code"] == "ACC_MM_ACCOUNT", "value_numeric"]
            st.metric("Mobile Money Accounts", f"{mm.iloc[0]:.2f}%" if not mm.empty else "N/A")

    st.subheader("Event Timeline")
    if fi_events.empty:
        st.info("No processed events available yet.")
    else:
        fig = px.timeline(
            fi_events,
            x_start="event_date",
            x_end="event_date",
            y="event_name",
            color="category",
            title="Cataloged Events",
        )
        st.plotly_chart(fig, use_container_width=True)

elif page == "Trends":
    st.subheader("Indicator Trends")
    if fi_obs.empty:
        st.info("Processed observations not found. Run notebooks to generate outputs in data/processed.")
    else:
        indicator = st.selectbox("Indicator", sorted(fi_obs["indicator_code"].unique()))
        subset = fi_obs[fi_obs["indicator_code"] == indicator]
        fig = px.line(subset, x="observation_date", y="value_numeric", markers=True, title=indicator)
        st.plotly_chart(fig, use_container_width=True)

elif page == "Forecasts":
    st.subheader("Forecasts with Confidence Intervals")
    if fi_forecasts.empty:
        st.info("Forecast outputs not found. Run forecasting notebook to generate data/processed/fi_forecasts.csv.")
    else:
        indicator = st.selectbox("Indicator", sorted(fi_forecasts["indicator_code"].unique()))
        subset = fi_forecasts[fi_forecasts["indicator_code"] == indicator]
        fig = px.line(subset, x="year", y="forecast", color="scenario", markers=True)
        if "lower" in subset.columns and "upper" in subset.columns:
            for scenario in subset["scenario"].unique():
                s = subset[subset["scenario"] == scenario]
                fig.add_traces(
                    px.line(s, x="year", y="lower").update_traces(line=dict(dash="dot")).data
                )
                fig.add_traces(
                    px.line(s, x="year", y="upper").update_traces(line=dict(dash="dot")).data
                )
        st.plotly_chart(fig, use_container_width=True)

elif page == "Inclusion Projections":
    st.subheader("Progress Toward 60% Target")
    if fi_forecasts.empty:
        st.info("Forecast outputs not found. Run forecasting notebook to generate data/processed/fi_forecasts.csv.")
    else:
        scenario = st.selectbox("Scenario", sorted(fi_forecasts["scenario"].unique()))
        subset = fi_forecasts[(fi_forecasts["scenario"] == scenario) & (fi_forecasts["indicator_code"] == "ACC_OWNERSHIP")]
        fig = px.line(subset, x="year", y="forecast", markers=True)
        fig.add_hline(y=60, line_dash="dash", annotation_text="60% Target")
        st.plotly_chart(fig, use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.write("Data download")
if not fi_obs.empty:
    st.sidebar.download_button("Download observations", fi_obs.to_csv(index=False), "fi_observations.csv")
if not fi_events.empty:
    st.sidebar.download_button("Download events", fi_events.to_csv(index=False), "fi_events.csv")
if not fi_forecasts.empty:
    st.sidebar.download_button("Download forecasts", fi_forecasts.to_csv(index=False), "fi_forecasts.csv")
