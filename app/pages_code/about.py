"""About / limitations page."""
import streamlit as st


def show():
    st.header("ℹ️ About the project")

    st.subheader("🔄 Methodology")
    steps = ["📥 Data<br><small>FAOSTAT · NASA · SoilGrids · Ecocrop</small>",
             "🧹 Cleaning<br><small>t/ha, drop missing & tiny crops</small>",
             "🛠️ Features<br><small>prev_yield, suitability, one-hot</small>",
             "🤖 Models<br><small>regression + classification</small>",
             "🏆 Recommendation<br><small>yield + suitability score</small>"]
    html = '<div class="flow">'
    for i, s in enumerate(steps):
        html += f'<div class="step" style="animation-delay:{i * 0.12}s">{s}</div>'
        if i < len(steps) - 1:
            html += '<div class="arrow">➜</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("❓ Research questions")
        st.markdown(
            """
            1. How are season rain, temperature and solar radiation related to crop yield?
            2. Which features matter most for predicting yield?
            3. Can we label a coming season's yield as High, Medium or Low for a country and crop?
            4. Which crop is the best choice for a country and year when yield and suitability are combined?
            """
        )
        st.subheader("🚀 Future work")
        st.markdown(
            """
            - Use only the first months of the season for a true **early** forecast.
            - Rebuild the dataset for 1990–2024 (the newer FAOSTAT file).
            - Add irrigation share and a rainfall suitability score.
            - Use several locations per country (or gridded averages) instead of one point.
            - Test models that predict without the previous-year yield for new regions.
            """
        )
    with c2:
        st.subheader("⚠️ Limitations")
        st.markdown(
            """
            - Yield is at **country level**, while climate and soil come from **one point** per country-crop.
            - **Irrigation is not modelled**, so rainfall suitability was skipped.
            - Climate covers the **full season**, so this is not yet a true "early" forecast.
            - Soil is **constant over time**; it was taken from SoilGrids 1 km maps because the REST API was paused.
            - **Ecocrop** ranges are old and general (one range per crop).
            - `prev_yield` carries about 97% of the Random Forest importance.
            - The test years are mostly "High" because yields trend upward over time.
            """
        )
