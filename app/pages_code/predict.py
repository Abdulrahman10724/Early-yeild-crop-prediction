"""Predict page: enter a country, crop, year and conditions, get the yield, its class and suitability."""
import time

import plotly.graph_objects as go
import streamlit as st
from streamlit_lottie import st_lottie

import utils


def gauge(value, title):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"valueformat": ".2f", "font": {"size": 34, "color": utils.DARK_GREEN}},
        title={"text": title, "font": {"size": 16}},
        gauge={
            "axis": {"range": [0, 1]},
            "bar": {"color": utils.DARK_GREEN, "thickness": 0.3},
            "steps": [
                {"range": [0, 0.4], "color": "#ffcdd2"},
                {"range": [0.4, 0.75], "color": "#fff3c4"},
                {"range": [0.75, 1], "color": "#c8e6c9"},
            ],
        },
    ))
    fig.update_layout(height=230, margin=dict(l=25, r=25, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def explain(climate, soil, eco, avg_climate, prev_yield, pred, cls, low, high):
    """Short plain-language reasons for the result."""
    lines = []
    t = climate["season_t2m"]
    if t < eco["eco_TOPMN"]:
        lines.append(f"🌡️ Mean season temperature ({t:.1f} °C) is **below** the crop's optimal range "
                     f"({eco['eco_TOPMN']:.0f}–{eco['eco_TOPMX']:.0f} °C).")
    elif t > eco["eco_TOPMX"]:
        lines.append(f"🌡️ Mean season temperature ({t:.1f} °C) is **above** the crop's optimal range "
                     f"({eco['eco_TOPMN']:.0f}–{eco['eco_TOPMX']:.0f} °C).")
    else:
        lines.append(f"🌡️ Mean season temperature ({t:.1f} °C) is **inside** the crop's optimal range "
                     f"({eco['eco_TOPMN']:.0f}–{eco['eco_TOPMX']:.0f} °C).")

    ph = soil["soil_ph"]
    if ph < eco["eco_PHOPMN"]:
        word = "below"
    elif ph > eco["eco_PHOPMX"]:
        word = "above"
    else:
        word = "inside"
    lines.append(f"🧪 Soil pH ({ph:.1f}) is **{word}** the optimal range "
                 f"({eco['eco_PHOPMN']:.1f}–{eco['eco_PHOPMX']:.1f}).")

    rain_diff = (climate["season_rain_mm"] - avg_climate["season_rain_mm"]) / avg_climate["season_rain_mm"] * 100
    if abs(rain_diff) < 5:
        lines.append("🌧️ Season rain is close to this pair's historical average.")
    else:
        more = "more" if rain_diff > 0 else "less"
        lines.append(f"🌧️ Season rain is {abs(rain_diff):.0f}% {more} than this pair's historical average.")

    lines.append(f"📅 Last year's yield ({prev_yield:.2f} t/ha) is the strongest input, so the prediction "
                 f"stays close to it ({pred:.2f} t/ha).")
    lines.append(f"🏷️ For this country and crop, Low is below {low:.2f} t/ha and High is above {high:.2f} t/ha "
                 f"(train years only), so {pred:.2f} t/ha is **{cls}**.")
    return lines


def show():
    df = utils.load_data()
    model = utils.load_model()
    features = model["features"]

    st.header("🔮 Predict crop yield")
    st.caption("Pick a country and crop. Climate sliders start at that pair's historical average, "
               "so you can try 'what if' scenarios (e.g. less rain).")

    # ---------- inputs
    c1, c2, c3, c4 = st.columns(4)
    countries = sorted(df["country"].unique())
    with c1:
        country = st.selectbox("Country", countries,
                               index=countries.index("Pakistan") if "Pakistan" in countries else 0)
    crops = utils.crops_of_country(df, country)  # only crops this country has after cleaning
    with c2:
        crop = st.selectbox("Crop", crops, format_func=utils.crop_label, key="crop_" + country)

    hist = utils.pair_history(df, country, crop)
    last_year = int(df["year"].max())
    first_year = int(df["year"].min())
    latest_yield = float(hist["yield_tonnes_ha"].iloc[-1])
    pair_key = country + "_" + crop  # widget keys per pair, so defaults reset when the pair changes

    with c3:
        year = st.number_input("Year", min_value=first_year, max_value=last_year + 5, value=last_year + 1,
                               step=1, key="year_" + pair_key)
    with c4:
        prev_yield = st.number_input("Previous-year yield (t/ha)", min_value=0.0, max_value=30.0,
                                     value=round(latest_yield, 2), step=0.05, format="%.2f",
                                     key="prev_" + pair_key,
                                     help=f"Auto-filled with the latest actual yield "
                                          f"({int(hist['year'].iloc[-1])}).")

    avg = utils.average_climate(df, country, crop)
    soil = utils.get_soil(df, country, crop)
    eco = utils.get_eco(df, crop)

    st.markdown("##### 🌦️ Season climate")
    s = st.columns(5)
    climate = {}
    slider_cfg = [
        ("season_rain_mm", "Rain (mm)", 0.0, max(hist["season_rain_mm"].max() * 1.5, 50.0), 5.0),
        ("season_t2m", "Mean temp (°C)", hist["season_t2m"].min() - 5, hist["season_t2m"].max() + 5, 0.1),
        ("season_tmax", "Max temp (°C)", hist["season_tmax"].min() - 5, hist["season_tmax"].max() + 5, 0.1),
        ("season_tmin", "Min temp (°C)", hist["season_tmin"].min() - 5, hist["season_tmin"].max() + 5, 0.1),
        ("season_solar", "Solar (MJ/m²/day)", hist["season_solar"].min() * 0.7, hist["season_solar"].max() * 1.3,
         0.1),
    ]
    for i, (col, label, lo, hi, step) in enumerate(slider_cfg):
        with s[i]:
            climate[col] = st.slider(label, min_value=float(round(lo, 1)), max_value=float(round(hi, 1)),
                                     value=float(round(avg[col], 1)), step=step, key=col + "_" + pair_key)

    st.markdown("##### 🟤 Soil (fixed for this location, from SoilGrids)")
    m = st.columns(4)
    m[0].metric("pH", f"{soil['soil_ph']:.2f}")
    m[1].metric("Clay", f"{soil['soil_clay_pct']:.1f} %")
    m[2].metric("Sand", f"{soil['soil_sand_pct']:.1f} %")
    m[3].metric("Organic carbon", f"{soil['soil_soc_g_kg']:.1f} g/kg")
    st.caption("📍 Location: " + hist["location"].iloc[0])

    analyze = st.button("🌱 Analyze", type="primary", width="stretch")
    if analyze:
        holder = st.empty()
        with holder.container():
            st_lottie(utils.load_lottie("loader.json"), height=110, key="loader_" + str(time.time()))
            st.caption("Growing your prediction...")
        time.sleep(1.0)
        holder.empty()
        st.session_state["analyzed_pair"] = pair_key

    if st.session_state.get("analyzed_pair") != pair_key:
        st.info("Set the inputs and press **Analyze**. After that, results update live when you move a slider.")
        return

    # ---------- prediction (same feature row as the notebook)
    x = utils.build_feature_row(features, country, crop, int(year), prev_yield, climate, soil, eco)
    pred = float(model["rf"].predict(x)[0])
    temp_suit = float(x["temp_suit"].iloc[0])
    ph_suit = float(x["ph_suit"].iloc[0])
    cls, low, high = utils.classify_yield(model, country, crop, pred)
    change = (pred - prev_yield) / prev_yield * 100 if prev_yield > 0 else 0.0

    st.divider()
    r1, r2, r3 = st.columns([1.3, 1, 1])
    with r1:
        utils.big_prediction(pred, change)
        st.markdown(f'<div style="text-align:center">Yield class: <span class="badge {cls}">{cls}</span></div>',
                    unsafe_allow_html=True)
    with r2:
        st.plotly_chart(gauge(temp_suit, "Temperature suitability"), width="stretch")
    with r3:
        st.plotly_chart(gauge(ph_suit, "pH suitability"), width="stretch")

    # history + predicted point
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist["year"], y=hist["yield_tonnes_ha"], mode="lines+markers", name="Actual yield",
                             line=dict(color=utils.FRESH_GREEN, width=3)))
    fig.add_trace(go.Scatter(x=[int(year)], y=[pred], mode="markers", name="Prediction",
                             marker=dict(symbol="star", size=22, color=utils.WHEAT_GOLD,
                                         line=dict(color=utils.DARK_GREEN, width=2))))
    fig.add_hline(y=low, line_dash="dot", line_color="#c62828", annotation_text="Low threshold")
    fig.add_hline(y=high, line_dash="dot", line_color=utils.FRESH_GREEN, annotation_text="High threshold")
    fig.update_layout(title=f"{utils.crop_label(crop)} in {country}", height=400, plot_bgcolor="white",
                      xaxis_title="Year", yaxis_title="Yield (t/ha)", legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, width="stretch")

    st.markdown("##### 💬 Why this result?")
    for line in explain(climate, soil, eco, avg, prev_yield, pred, cls, low, high):
        st.markdown("- " + line)
    st.markdown('<div class="note">Random Forest model. <b>prev_yield</b> carries most of the model\'s '
                'importance, and climate covers the full season, so this is not yet a true "early" '
                'forecast. Years after the data ends are treated like the last known year by the trees.</div>',
                unsafe_allow_html=True)
