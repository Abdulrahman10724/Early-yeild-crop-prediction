"""Early Crop Yield Prediction and Recommendation - Streamlit UI.

Run from the project folder:
    streamlit run app/app.py
"""
import streamlit as st
from streamlit_option_menu import option_menu

st.set_page_config(page_title="Early Crop Yield Prediction", page_icon="🌾", layout="wide")

import utils  # noqa: E402  (after set_page_config)
from pages_code import home, explorer, predict, recommend, performance, about  # noqa: E402

utils.load_css()

PAGES = {
    "Home": home,
    "Data Explorer": explorer,
    "Predict": predict,
    "Recommendation": recommend,
    "Model Performance": performance,
    "About": about,
}

selected = option_menu(
    menu_title=None,
    options=list(PAGES.keys()),
    icons=["house", "bar-chart-line", "magic", "trophy", "speedometer2", "info-circle"],
    orientation="horizontal",
    default_index=0,
    styles={
        "container": {"padding": "4px", "background-color": "#ffffff", "border-radius": "14px"},
        "icon": {"color": utils.WHEAT_GOLD, "font-size": "16px"},
        "nav-link": {"font-size": "14px", "margin": "0 2px", "white-space": "nowrap", "--hover-color": "#e8f5e9"},
        "nav-link-selected": {"background-color": utils.DARK_GREEN, "font-weight": "600"},
    },
)

PAGES[selected].show()

st.markdown(
    '<div class="footer">FAST University Karachi · Introduction to Data Science · '
    "Abdul Rahman (25K-2508) & Shahmir Shahid (25K-2510)</div>",
    unsafe_allow_html=True,
)
