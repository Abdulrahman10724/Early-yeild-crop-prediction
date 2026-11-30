"""Shared helpers for the Streamlit app.

Loads the model and data once (cached), and holds the exact same
suitability() and feature-row logic as yield_project.ipynb.
"""
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
ASSETS = APP_DIR / "assets"

# colours used across the app (agriculture theme)
DARK_GREEN = "#1b5e20"
FRESH_GREEN = "#43a047"
WHEAT_GOLD = "#e4b648"
SOIL_BROWN = "#6d4c41"
LIGHT_BG = "#f7f9f2"

CROP_ICONS = {"Maize (corn)": "🌽", "Rice": "🍚", "Soya beans": "🫘", "Wheat": "🌾"}
CROP_COLORS = {"Maize (corn)": WHEAT_GOLD, "Rice": "#4fc3f7", "Soya beans": SOIL_BROWN, "Wheat": FRESH_GREEN}

CLIMATE_COLS = ["season_rain_mm", "season_t2m", "season_tmax", "season_tmin", "season_solar"]
SOIL_COLS = ["soil_ph", "soil_clay_pct", "soil_sand_pct", "soil_soc_g_kg"]
ECO_COLS = ["eco_TMIN", "eco_TOPMN", "eco_TOPMX", "eco_TMAX", "eco_PHMIN", "eco_PHOPMN", "eco_PHOPMX", "eco_PHMAX"]

NICE_NAMES = {
    "yield_tonnes_ha": "Yield (t/ha)",
    "season_rain_mm": "Season rain (mm)",
    "season_t2m": "Mean temperature (°C)",
    "season_tmax": "Max temperature (°C)",
    "season_tmin": "Min temperature (°C)",
    "season_solar": "Solar radiation (MJ/m²/day)",
    "soil_ph": "Soil pH",
    "soil_clay_pct": "Clay (%)",
    "soil_sand_pct": "Sand (%)",
    "soil_soc_g_kg": "Soil organic carbon (g/kg)",
}


# ---------------------------------------------------------------- loading
@st.cache_resource
def load_model():
    """model.pkl is written by the last cell of yield_project.ipynb."""
    return joblib.load(APP_DIR / "model.pkl")


@st.cache_data
def load_data():
    """The notebook's final df (cleaned + features), written next to model.pkl."""
    return pd.read_csv(APP_DIR / "model_data.csv")


@st.cache_data
def load_lottie(name):
    with open(ASSETS / name, encoding="utf-8") as f:
        return json.load(f)


def load_css():
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)


def crop_label(crop):
    return CROP_ICONS.get(crop, "🌱") + " " + crop


# ---------------------------------------------------------------- notebook logic
def suitability(value, abs_min, opt_min, opt_max, abs_max):
    """Same as the notebook: 1 inside the optimal range, 0 at/after the absolute limits."""
    if value >= opt_min and value <= opt_max:
        return 1.0
    if value <= abs_min or value >= abs_max:
        return 0.0
    if value < opt_min:
        return (value - abs_min) / (opt_min - abs_min)
    return (abs_max - value) / (abs_max - opt_max)


def get_eco(df, crop):
    """Ecocrop ranges of a crop (same for every row of that crop)."""
    r = df[df["crop"] == crop].iloc[0]
    eco = {}
    for c in ECO_COLS:
        eco[c] = float(r[c])
    return eco


def get_soil(df, country, crop):
    """Soil values of a country-crop pair (constant over the years)."""
    r = df[(df["country"] == country) & (df["crop"] == crop)].iloc[0]
    soil = {}
    for c in SOIL_COLS:
        soil[c] = float(r[c])
    return soil


def build_feature_row(features, country, crop, year, prev_yield, climate, soil, eco):
    """One-row DataFrame with the model's features, built like the notebook does it."""
    row = {}
    for f in features:
        row[f] = 0  # one-hot columns start at 0

    row["year"] = year
    row["prev_yield"] = prev_yield
    for c in CLIMATE_COLS:
        row[c] = climate[c]
    for c in ["soil_ph", "soil_clay_pct", "soil_sand_pct", "soil_soc_g_kg"]:
        row[c] = soil[c]

    row["temp_suit"] = suitability(climate["season_t2m"], eco["eco_TMIN"], eco["eco_TOPMN"],
                                   eco["eco_TOPMX"], eco["eco_TMAX"])
    row["ph_suit"] = suitability(soil["soil_ph"], eco["eco_PHMIN"], eco["eco_PHOPMN"],
                                 eco["eco_PHOPMX"], eco["eco_PHMAX"])

    # pd.get_dummies names: "crop_<crop>" and "country_<country>"
    if "crop_" + crop in row:
        row["crop_" + crop] = 1
    if "country_" + country in row:
        row["country_" + country] = 1

    return pd.DataFrame([row], columns=features)


def classify_yield(model, country, crop, value):
    """High / Medium / Low with the pair's train-only thresholds (same rule as the notebook)."""
    low = model["low_th"][(country, crop)]
    high = model["high_th"][(country, crop)]
    if value < low:
        return "Low", low, high
    if value > high:
        return "High", low, high
    return "Medium", low, high


def pair_history(df, country, crop):
    d = df[(df["country"] == country) & (df["crop"] == crop)]
    return d.sort_values("year")


def average_climate(df, country, crop):
    d = pair_history(df, country, crop)
    climate = {}
    for c in CLIMATE_COLS:
        climate[c] = float(d[c].mean())
    return climate


def crops_of_country(df, country):
    return sorted(df[df["country"] == country]["crop"].unique())


def climate_slider_config(hist):
    """(column, label, min, max, step) for the climate sliders, based on a pair's history."""
    return [
        ("season_rain_mm", "Rain (mm)", 0.0, max(hist["season_rain_mm"].max() * 1.5, 50.0), 5.0),
        ("season_t2m", "Mean temp (°C)", hist["season_t2m"].min() - 5, hist["season_t2m"].max() + 5, 0.1),
        ("season_tmax", "Max temp (°C)", hist["season_tmax"].min() - 5, hist["season_tmax"].max() + 5, 0.1),
        ("season_tmin", "Min temp (°C)", hist["season_tmin"].min() - 5, hist["season_tmin"].max() + 5, 0.1),
        ("season_solar", "Solar (MJ/m²/day)", hist["season_solar"].min() * 0.7, hist["season_solar"].max() * 1.3,
         0.1),
    ]


RECOMMEND_COLS = ["Crop", "Predicted yield (t/ha)", "Relative yield", "Suitability", "Score"]
EXTRA_COLS = ["Previous yield (t/ha)", "Temp suitability", "pH suitability", "Class"]


def recommend(model, df, country, year, w1=0.6, w2=0.4, scenario=None):
    """Notebook's recommend(), plus a few extra columns for the UI (previous yield,
    the two suitabilities and the High/Medium/Low class).

    Year with data: uses the real rows, exactly like the notebook.
    Future year: scenario = {crop: (prev_yield, climate_dict)} from the user's answers;
    a crop missing from it gets average climate and its latest actual yield."""
    rf = model["rf"]
    features = model["features"]
    crop_median = model["crop_median"]
    if scenario is None:
        scenario = {}

    rows = df[(df["country"] == country) & (df["year"] == year)]
    result = []
    if len(rows) > 0:
        # exactly like the notebook
        for i in range(len(rows)):
            r = rows.iloc[i]
            pred = rf.predict(rows[features].iloc[[i]])[0]
            rel_yield = pred / crop_median[r["crop"]]
            suit = (r["temp_suit"] + r["ph_suit"]) / 2
            score = w1 * rel_yield + w2 * suit
            cls = classify_yield(model, country, r["crop"], pred)[0]
            result.append([r["crop"], round(pred, 2), round(rel_yield, 2), round(suit, 2), round(score, 2),
                           r["prev_yield"], r["temp_suit"], r["ph_suit"], cls])
    else:
        # future year: built from the user's answers (or defaults)
        for crop in crops_of_country(df, country):
            if crop in scenario:
                prev, climate = scenario[crop]
            else:
                hist = pair_history(df, country, crop)
                prev = float(hist["yield_tonnes_ha"].iloc[-1])
                climate = average_climate(df, country, crop)
            x = build_feature_row(features, country, crop, year, prev, climate,
                                  get_soil(df, country, crop), get_eco(df, crop))
            pred = rf.predict(x)[0]
            temp_suit = x["temp_suit"].iloc[0]
            ph_suit = x["ph_suit"].iloc[0]
            rel_yield = pred / crop_median[crop]
            suit = (temp_suit + ph_suit) / 2
            score = w1 * rel_yield + w2 * suit
            cls = classify_yield(model, country, crop, pred)[0]
            result.append([crop, round(pred, 2), round(rel_yield, 2), round(suit, 2), round(score, 2),
                           prev, temp_suit, ph_suit, cls])

    table = pd.DataFrame(result, columns=RECOMMEND_COLS + EXTRA_COLS)
    return table.sort_values("Score", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------- animated widgets
def count_up_cards(cards, height=150):
    """Row of stat cards whose numbers count up from 0.
    cards = list of dicts: icon, value, label, decimals (opt), suffix (opt), color (opt)."""
    html_cards = ""
    for i, c in enumerate(cards):
        color = c.get("color", DARK_GREEN)
        html_cards += f"""
        <div class="card" style="animation-delay:{i * 0.12}s;border-top:5px solid {color}">
          <div class="icon">{c['icon']}</div>
          <div class="num" style="color:{color}" data-target="{c['value']}" data-dec="{c.get('decimals', 0)}"
               data-suffix="{c.get('suffix', '')}">0</div>
          <div class="label">{c['label']}</div>
        </div>"""
    html = """
    <style>
      body {margin:0; font-family: 'Source Sans Pro', 'Segoe UI', sans-serif; background: transparent;}
      .row {display:flex; gap:16px; flex-wrap:wrap;}
      .card {flex:1; min-width:120px; background:#fff; border-radius:16px; padding:14px 10px;
             box-shadow:0 4px 14px rgba(27,94,32,.12); text-align:center;
             opacity:0; animation: up .7s ease forwards;}
      .icon {font-size:28px;}
      .num {font-size:34px; font-weight:800; line-height:1.2;}
      .label {color:#5d6b5e; font-size:14px;}
      @keyframes up {from {opacity:0; transform:translateY(25px);} to {opacity:1; transform:none;}}
    </style>
    <div class="row">""" + html_cards + """</div>
    <script>
      document.querySelectorAll('.num').forEach(function (el) {
        var target = parseFloat(el.dataset.target), dec = parseInt(el.dataset.dec), suf = el.dataset.suffix;
        var start = null, dur = 1400;
        function step(ts) {
          if (!start) start = ts;
          var p = Math.min((ts - start) / dur, 1);
          var eased = 1 - Math.pow(1 - p, 3);
          el.textContent = (target * eased).toLocaleString(undefined,
              {minimumFractionDigits: dec, maximumFractionDigits: dec}) + suf;
          if (p < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    </script>"""
    st.iframe(html, height=height)


def big_prediction(value, change_pct, unit="t/ha", height=190):
    """Big animated predicted-yield number with a green/red arrow for the change vs last year."""
    if change_pct >= 0:
        arrow, color = "▲", FRESH_GREEN
    else:
        arrow, color = "▼", "#c62828"
    html = f"""
    <style>
      body {{margin:0; font-family:'Source Sans Pro','Segoe UI',sans-serif;}}
      .box {{background:linear-gradient(135deg,{DARK_GREEN},{FRESH_GREEN}); color:#fff; border-radius:20px;
             padding:18px 24px; text-align:center; animation: pop .6s ease;}}
      .t {{font-size:15px; opacity:.9; letter-spacing:.5px;}}
      .v {{font-size:56px; font-weight:800; line-height:1.1;}}
      .u {{font-size:22px; font-weight:600;}}
      .c {{display:inline-block; margin-top:6px; background:#fff; color:{color}; border-radius:30px;
           padding:3px 14px; font-weight:700;}}
      @keyframes pop {{from {{transform:scale(.85); opacity:0}} to {{transform:none; opacity:1}}}}
    </style>
    <div class="box">
      <div class="t">PREDICTED YIELD</div>
      <div><span class="v" id="v">0.00</span> <span class="u">{unit}</span></div>
      <div class="c">{arrow} {abs(change_pct):.1f}% vs last year</div>
    </div>
    <script>
      var el = document.getElementById('v'), target = {value:.4f}, start = null;
      function step(ts) {{
        if (!start) start = ts;
        var p = Math.min((ts - start) / 1200, 1);
        el.textContent = (target * (1 - Math.pow(1 - p, 3))).toFixed(2);
        if (p < 1) requestAnimationFrame(step);
      }}
      requestAnimationFrame(step);
    </script>"""
    st.iframe(html, height=height)
