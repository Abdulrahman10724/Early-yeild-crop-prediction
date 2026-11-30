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
        steps = [
            ("📈", "Regression", "Predict country-level crop yield (t/ha) from last year's yield, season "
             "climate, soil and crop suitability. Random Forest, Linear Regression, Decision Tree."),
            ("🏷️", "Classification", "Label the yield High / Medium / Low. Thresholds are the 33rd and 66th "
             "percentile of each country-crop pair, from train years only."),
            ("🏆", "Recommendation", "Rank crops for a country and year: "
             "score = 0.6 × relative yield + 0.4 × suitability."),
        ]
        html = '<div class="steps">'
        for i, (icon, title, text) in enumerate(steps):
            html += (f'<div class="step-item" style="animation-delay:{i * 0.15}s">'
                     f'<div class="step-dot">{icon}</div>'
                     f'<div class="step-body"><div class="step-num">Part {i + 1}</div>'
                     f'<h4>{title}</h4><p>{text}</p></div></div>')
        html += '</div>'
        st.markdown(html, unsafe_allow_html=True)

    # ---- data sources: flip cards (hover to see what each source gives)
    st.subheader("📚 Data sources")
    st.caption("Hover over a card to see what it gives the model.")
    sources = [
        ("🌾", "FAOSTAT", "Crop yield", "Crop yield and harvested area per country and year."),
        ("🛰️", "NASA POWER", "Season climate", "Growing-season rain, mean / max / min temperature, solar radiation."),
        ("🟤", "SoilGrids", "Soil", "Soil pH, clay, sand, silt, organic carbon at one location per country-crop."),
        ("📖", "Ecocrop (FAO)", "Crop needs", "Optimal and absolute temperature and pH ranges of each crop."),
    ]
    html = '<div class="flip-grid">'
    for i, (icon, title, short, text) in enumerate(sources):
        html += (f'<div class="flip" style="animation-delay:{i * 0.1}s"><div class="flip-inner">'
                 f'<div class="flip-front"><div class="flip-icon">{icon}</div><div class="flip-title">{title}</div>'
                 f'<span>{short}</span></div>'
                 f'<div class="flip-back"><div class="flip-title">{title}</div><p>{text}</p></div>'
                 f'</div></div>')
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

    # ---- team
    st.subheader("👥 Team")
    team = [("Abdul Rahman", "25K-2508"), ("Shahmir Shahid", "25K-2510")]
    html = '<div class="team-grid">'
    for name, roll in team:
        initials = "".join(w[0] for w in name.split())
        html += (f'<div class="member"><div class="avatar">{initials}</div>'
                 f'<div><h4>{name}</h4><p>{roll}</p></div></div>')
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Introduction to Data Science · FAST University Karachi")
