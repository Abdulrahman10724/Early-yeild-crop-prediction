"""Home / Project overview page."""
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_lottie import st_lottie

import utils


def location_table(df):
    """One row per location: lat/lon, crops grown there, soil pH (from the model data)."""
    rows = []
    for loc, d in df.groupby("location"):
        crops = sorted(d["crop"].unique())
        icons = " ".join(utils.CROP_ICONS[c] for c in crops)
        rows.append({
            "location": loc,
            "country": d["country"].iloc[0],
            "lat": d["lat"].iloc[0],
            "lon": d["lon"].iloc[0],
            "crops": ", ".join(crops),
            "icons": icons,
            "soil_ph": round(d["soil_ph"].mean(), 2),
            "n_crops": len(crops),
        })
    return pd.DataFrame(rows)


def show():
    df = utils.load_data()
    locs = location_table(df)

    # ---- animated banner
    left, right = st.columns([3, 1])
    with left:
        st.markdown(
            """
            <div class="banner">
              <h1>🌾 Early Crop Yield Prediction &amp; Recommendation</h1>
              <p>A machine-learning decision-support system that predicts crop yield, labels it
                 High / Medium / Low, and ranks the best crops for a country and year.</p>
              <span class="tag">FAOSTAT · NASA POWER · SoilGrids · Ecocrop</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st_lottie(utils.load_lottie("plant_grow.json"), height=190, key="home_plant")

    # ---- stat cards (computed from the data)
    st.write("")
    utils.count_up_cards([
        {"icon": "🌍", "value": df["country"].nunique(), "label": "Countries", "color": utils.DARK_GREEN},
        {"icon": "🌱", "value": df["crop"].nunique(), "label": "Crops", "color": utils.FRESH_GREEN},
        {"icon": "📍", "value": len(locs), "label": "Locations", "color": utils.WHEAT_GOLD},
        {"icon": "🧾", "value": len(df), "label": "Records (country · crop · year)", "color": utils.SOIL_BROWN},
    ])
    st.caption(
        f"Years {int(df['year'].min())}–{int(df['year'].max())} after cleaning and creating the "
        "previous-year yield feature (the first year of every country-crop pair is used only as a lag)."
    )

    # ---- map + three parts
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("🗺️ Study locations")
        fig = px.scatter_geo(
            locs, lat="lat", lon="lon", color="country", size="n_crops", size_max=14,
            hover_name="location",
            hover_data={"country": True, "crops": True, "soil_ph": True, "lat": False, "lon": False,
                        "n_crops": False},
            projection="natural earth",
        )
        fig.update_geos(showland=True, landcolor="#eef3e6", showocean=True, oceancolor="#e3f2fd",
                        showcountries=True, countrycolor="#c5cfc0")
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                          paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("🧩 Three parts")
        st.markdown(
            """
            <div class="agri-card delay1"><h4>📈 1. Regression</h4>
              <p>Predict country-level crop yield (t/ha) from last year's yield, season climate,
                 soil and crop suitability. Random Forest, Linear Regression, Decision Tree.</p></div>
            <div class="agri-card gold delay2"><h4>🏷️ 2. Classification</h4>
              <p>Label the yield High / Medium / Low. Thresholds are the 33rd and 66th percentile of
                 each country-crop pair, from train years only.</p></div>
            <div class="agri-card soil delay3"><h4>🏆 3. Recommendation</h4>
              <p>Rank crops for a country and year:
                 score = 0.6 × relative yield + 0.4 × suitability.</p></div>
            """,
            unsafe_allow_html=True,
        )

    # ---- data sources + team
    st.subheader("📚 Data sources")
    s1, s2, s3, s4 = st.columns(4)
    sources = [
        (s1, "🌾 FAOSTAT", "Crop yield and harvested area per country and year.", ""),
        (s2, "🛰️ NASA POWER", "Growing-season rain, mean / max / min temperature, solar radiation.", "gold"),
        (s3, "🟤 SoilGrids", "Soil pH, clay, sand, silt, organic carbon at one location per country-crop.", "soil"),
        (s4, "📖 Ecocrop (FAO)", "Optimal and absolute temperature and pH ranges of each crop.", "dark"),
    ]
    for col, title, text, cls in sources:
        with col:
            st.markdown(f'<div class="agri-card {cls}"><h4>{title}</h4><p>{text}</p></div>',
                        unsafe_allow_html=True)

    st.subheader("👥 Team")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown('<div class="agri-card"><h4>Abdul Rahman</h4><p>25K-2508</p></div>', unsafe_allow_html=True)
    with t2:
        st.markdown('<div class="agri-card gold"><h4>Shahmir Shahid</h4><p>25K-2510</p></div>',
                    unsafe_allow_html=True)
    st.caption("Introduction to Data Science · FAST University Karachi")
