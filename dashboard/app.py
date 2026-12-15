from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# -------------------- Configuration --------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "datasets" / "IMD_Historical_Rainfall_5_Districts_2006_2016.csv"
DISTRICTS = ["Pune", "Nashik", "Solapur", "Nagpur", "Satara"]
SEASONS = {
    "Winter (Jan–Feb)": [1, 2],
    "Pre-monsoon (Mar–May)": [3, 4, 5],
    "Monsoon (Jun–Sep)": [6, 7, 8, 9],
    "Post-monsoon (Oct–Dec)": [10, 11, 12],
}

st.set_page_config(
    page_title="Maharashtra Smart Agriculture",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Styling --------------------
st.markdown("""
<style>
:root { --green: #174b35; --light: #f4f8f4; }
.stApp { background: #f7faf7; }
[data-testid="stSidebar"] { background: #173d2b; }
[data-testid="stSidebar"] * { color: #ffffff; }
[data-testid="stMetric"] {
  background: #ffffff; border: 1px solid #e2ebe3;
  padding: 15px; border-radius: 12px;
}
h1, h2, h3 { color: #1c4932; }
.block-container { padding-top: 2rem; }
.small-note { color: #68756d; font-size: 0.88rem; }
</style>
""", unsafe_allow_html=True)

# -------------------- Data loading --------------------
@st.cache_data
def load_data(path: str):
    data = pd.read_csv(path)
    required = {"Date", "District", "Rainfall_mm_per_day"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(sorted(missing)))
    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data["District"] = (
        data["District"].astype(str).str.strip()
        .replace({"NASIK": "Nashik", "Nasik": "Nashik"})
    )
    data["Rainfall_mm_per_day"] = pd.to_numeric(
        data["Rainfall_mm_per_day"], errors="coerce"
    )
    data = data.dropna(subset=["Date", "Rainfall_mm_per_day"])
    data = data[data["District"].isin(DISTRICTS)].copy()
    data["Year"] = data["Date"].dt.year
    data["Month"] = data["Date"].dt.month
    data["Month_Name"] = data["Date"].dt.strftime("%b")
    data["Season"] = data["Month"].map(
        {m: season for season, months in SEASONS.items() for m in months}
    )
    return data.sort_values(["District", "Date"])

def show_empty():
    st.warning("The historical five-district CSV file was not found.")
    st.markdown("Place this file in the `datasets` folder:")
    st.code("datasets/IMD_Historical_Rainfall_5_Districts_2006_2016.csv")
    st.markdown("Then restart the app using `run_dashboard.bat`.")

# -------------------- Sidebar and app header --------------------
st.sidebar.title("🌾 Smart Agriculture")
st.sidebar.caption("Maharashtra | IMD historical rainfall")
page = st.sidebar.radio(
    "Dashboard",
    [
        "Overview",
        "Historical Trends",
        "Seasonal Analysis",
        "District Comparison",
        "Rainfall & Drought Indicators",
        "Agriculture Insights",
        "Data Explorer",
    ],
)
st.sidebar.divider()
st.sidebar.caption("Study area")
st.sidebar.write("Pune • Nashik • Solapur • Nagpur • Satara")

st.title("🌾 AI-Based Smart Agriculture & Drought Risk Monitoring")
st.caption("Historical rainfall analytics for five selected districts of Maharashtra")

if not DATA_FILE.exists():
    show_empty()
    st.stop()

try:
    df = load_data(str(DATA_FILE))
except Exception as exc:
    st.error(f"Could not read the dataset: {exc}")
    st.stop()

if df.empty:
    st.error("The file loaded, but no usable records were found for the five selected districts.")
    st.stop()

# Filters used on analytical pages
available_districts = [d for d in DISTRICTS if d in df["District"].unique()]
with st.sidebar:
    selected_districts = st.multiselect(
        "Filter districts",
        available_districts,
        default=available_districts,
        key="district_filter",
    )
    min_date = df["Date"].min().date()
    max_date = df["Date"].max().date()
    date_range = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key="date_filter",
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered = df[
    df["District"].isin(selected_districts)
    & df["Date"].dt.date.between(start_date, end_date)
].copy()

if not selected_districts:
    st.info("Select at least one district in the sidebar.")
    st.stop()

# -------------------- Overview --------------------
if page == "Overview":
    st.subheader("Project overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Districts monitored", f"{df['District'].nunique()}")
    c2.metric("Historical records", f"{len(df):,}")
    c3.metric("First observation", df["Date"].min().strftime("%d %b %Y"))
    c4.metric("Last observation", df["Date"].max().strftime("%d %b %Y"))

    st.info(
        "This project analyzes one historical IMD gridded-rainfall extraction for five districts. "
        "The historical values represent the nearest 0.25° grid cell to each district headquarters, "
        "not a district-wide spatial average."
    )

    annual = (
        filtered.groupby(["Year", "District"], as_index=False)["Rainfall_mm_per_day"]
        .sum().rename(columns={"Rainfall_mm_per_day": "Annual rainfall (mm)"})
    )
    st.plotly_chart(
        px.line(
            annual, x="Year", y="Annual rainfall (mm)", color="District",
            markers=True, title="Annual rainfall totals by district",
        ),
        use_container_width=True,
    )

    left, right = st.columns(2)
    with left:
        monthly = (
            filtered.groupby(["Month", "District"], as_index=False)["Rainfall_mm_per_day"]
            .mean().rename(columns={"Rainfall_mm_per_day": "Mean daily rainfall (mm)"})
        )
        st.plotly_chart(
            px.line(monthly, x="Month", y="Mean daily rainfall (mm)", color="District",
                    markers=True, title="Average daily rainfall by calendar month"),
            use_container_width=True,
        )
    with right:
        dist = filtered.groupby("District", as_index=False)["Rainfall_mm_per_day"].agg(
            ["mean", "median", "max"]
        ).reset_index()
        st.plotly_chart(
            px.bar(dist, x="District", y="mean", color="District",
                   title="Mean daily rainfall by district",
                   labels={"mean": "Mean daily rainfall (mm)"}),
            use_container_width=True,
        )

# -------------------- Historical Trends --------------------
elif page == "Historical Trends":
    st.subheader("Historical rainfall trends")
    dname = st.selectbox("Choose a district", selected_districts)
    d = filtered[filtered["District"] == dname].copy()
    monthly = (
        d.set_index("Date")["Rainfall_mm_per_day"]
        .resample("MS").sum().reset_index(name="Monthly rainfall (mm)")
    )
    annual = (
        d.groupby("Year", as_index=False)["Rainfall_mm_per_day"].sum()
        .rename(columns={"Rainfall_mm_per_day": "Annual rainfall (mm)"})
    )
    a, b = st.columns(2)
    with a:
        st.plotly_chart(
            px.line(monthly, x="Date", y="Monthly rainfall (mm)",
                    title=f"{dname}: monthly rainfall totals"),
            use_container_width=True,
        )
    with b:
        st.plotly_chart(
            px.bar(annual, x="Year", y="Annual rainfall (mm)",
                   title=f"{dname}: annual rainfall totals"),
            use_container_width=True,
        )
    st.markdown("#### Daily rainfall distribution")
    st.plotly_chart(
        px.histogram(d, x="Rainfall_mm_per_day", nbins=40,
                     title=f"{dname}: distribution of daily grid-cell rainfall",
                     labels={"Rainfall_mm_per_day": "Daily rainfall (mm)"}),
        use_container_width=True,
    )
    st.dataframe(annual, use_container_width=True, hide_index=True)

# -------------------- Seasonal Analysis --------------------
elif page == "Seasonal Analysis":
    st.subheader("Seasonal rainfall analysis")
    st.caption("Season groupings are calendar-month groupings used for descriptive analysis.")
    seasonal = (
        filtered.groupby(["District", "Year", "Season"], as_index=False)["Rainfall_mm_per_day"]
        .sum().rename(columns={"Rainfall_mm_per_day": "Seasonal rainfall (mm)"})
    )
    season_order = list(SEASONS.keys())
    seasonal["Season"] = pd.Categorical(seasonal["Season"], categories=season_order, ordered=True)
    season_avg = (
        seasonal.groupby(["District", "Season"], observed=False, as_index=False)["Seasonal rainfall (mm)"]
        .mean()
    )
    st.plotly_chart(
        px.bar(season_avg, x="Season", y="Seasonal rainfall (mm)", color="District",
               barmode="group", title="Average seasonal rainfall across available years"),
        use_container_width=True,
    )
    st.plotly_chart(
        px.line(seasonal, x="Year", y="Seasonal rainfall (mm)", color="District",
                facet_col="Season", facet_col_wrap=2, markers=True,
                title="Seasonal rainfall totals by year"),
        use_container_width=True,
    )
    st.dataframe(season_avg, use_container_width=True, hide_index=True)

# -------------------- District Comparison --------------------
elif page == "District Comparison":
    st.subheader("District-wise comparison")
    annual = (
        filtered.groupby(["Year", "District"], as_index=False)["Rainfall_mm_per_day"]
        .sum().rename(columns={"Rainfall_mm_per_day": "Annual rainfall (mm)"})
    )
    years = sorted(annual["Year"].unique())
    year = st.selectbox("Select year to compare", years, index=len(years)-1)
    comp = annual[annual["Year"] == year]
    st.plotly_chart(
        px.bar(comp, x="District", y="Annual rainfall (mm)", color="District",
               title=f"Annual rainfall comparison — {year}"),
        use_container_width=True,
    )
    st.markdown("#### Summary statistics for selected period")
    stats = (
        filtered.groupby("District")["Rainfall_mm_per_day"]
        .agg(Mean_daily_rainfall="mean", Median_daily_rainfall="median",
             Maximum_daily_rainfall="max", Total_recorded_rainfall="sum")
        .reset_index()
    )
    st.dataframe(stats, use_container_width=True, hide_index=True)

# -------------------- Rainfall & Drought Indicators --------------------
elif page == "Rainfall & Drought Indicators":
    st.subheader("Rainfall variability and relative low-rainfall indicators")
    st.warning(
        "These are exploratory indicators calculated from this dataset only. "
        "They are not SPI/SPEI, not an official drought classification, and not a validated forecast."
    )
    annual = (
        filtered.groupby(["District", "Year"], as_index=False)["Rainfall_mm_per_day"]
        .sum().rename(columns={"Rainfall_mm_per_day": "Annual rainfall (mm)"})
    )
    baseline = annual.groupby("District")["Annual rainfall (mm)"].transform("mean")
    annual["Deviation from district-period mean (%)"] = np.where(
        baseline != 0,
        (annual["Annual rainfall (mm)"] - baseline) / baseline * 100,
        np.nan,
    )
    annual["Relative rainfall signal"] = np.select(
        [
            annual["Deviation from district-period mean (%)"] <= -20,
            annual["Deviation from district-period mean (%)"] < -10,
            annual["Deviation from district-period mean (%)"] >= 10,
        ],
        ["Markedly below period mean", "Below period mean", "Above period mean"],
        default="Near period mean",
    )
    st.plotly_chart(
        px.bar(
            annual, x="Year", y="Deviation from district-period mean (%)",
            color="District", barmode="group",
            title="Annual rainfall deviation from each district's own period mean",
        ),
        use_container_width=True,
    )
    st.dataframe(annual.sort_values(["District", "Year"]),
                 use_container_width=True, hide_index=True)
    st.caption(
        "The period mean is calculated from the years available in the selected date range. "
        "A relative low-rainfall signal should not be interpreted as proof of agricultural drought."
    )

# -------------------- Agriculture Insights --------------------
elif page == "Agriculture Insights":
    st.subheader("Agriculture-oriented interpretation")
    st.write(
        "Rainfall timing and variability can be relevant to agricultural planning. "
        "The following summaries describe rainfall records; they do not prescribe crop actions."
    )
    season_totals = (
        filtered.groupby(["District", "Season"], as_index=False)["Rainfall_mm_per_day"]
        .mean().rename(columns={"Rainfall_mm_per_day": "Average daily rainfall (mm)"})
    )
    st.plotly_chart(
        px.bar(season_totals, x="District", y="Average daily rainfall (mm)",
               color="Season", barmode="group",
               title="Average daily rainfall by district and season"),
        use_container_width=True,
    )
    for district in selected_districts:
        d = filtered[filtered["District"] == district]
        if d.empty:
            continue
        wettest_month = (
            d.groupby("Month")["Rainfall_mm_per_day"].mean().idxmax()
        )
        month_name = pd.Timestamp(2000, int(wettest_month), 1).strftime("%B")
        st.markdown(
            f"**{district}:** The highest average daily rainfall in the selected records "
            f"occurs in **{month_name}**. This is a descriptive result, not a crop recommendation."
        )
    st.info(
        "For crop-specific advice, additional verified information is required, such as crop type, "
        "sowing dates, soil moisture, irrigation access and current local agricultural guidance."
    )

# -------------------- Data Explorer --------------------
elif page == "Data Explorer":
    st.subheader("Historical rainfall data explorer")
    st.write(f"Showing **{len(filtered):,}** rows for the selected filters.")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    st.download_button(
        "Download filtered CSV",
        filtered.to_csv(index=False).encode("utf-8"),
        file_name="filtered_five_district_historical_rainfall.csv",
        mime="text/csv",
    )

st.divider()
st.markdown(
    '<p class="small-note">Data source: supplied IMD historical gridded-rainfall extraction (2006–2016). '
    'Values are nearest-grid-cell observations to district headquarters, not district-wide spatial averages. '
    'No official drought diagnosis or validated predictive model is provided.</p>',
    unsafe_allow_html=True,
)
