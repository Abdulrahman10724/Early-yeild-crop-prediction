"""Recommendation page: rank the crops of a country for a year."""
import streamlit as st

import utils

MEDALS = ["🥇", "🥈", "🥉", "🏅"]


def show():
    df = utils.load_data()
    model = utils.load_model()

    st.header("🏆 Crop recommendation")
    st.caption("score = w1 × relative yield + w2 × suitability.  Relative yield = predicted yield ÷ the crop's "
               "median yield in train years; suitability = (temperature suitability + pH suitability) / 2.")

    countries = sorted(df["country"].unique())
    last_year = int(df["year"].max())

    c1, c2, c3 = st.columns([2, 1, 2])
    with c1:
        country = st.selectbox("Country", countries,
                               index=countries.index("Pakistan") if "Pakistan" in countries else 0)
    years = sorted(df[df["country"] == country]["year"].unique().tolist()) + [last_year + 1]
    with c2:
        year = st.selectbox("Year", years, index=len(years) - 2)  # default: last year with data
    with c3:
        w1 = st.slider("Weight on yield (w1)", 0.0, 1.0, 0.6, 0.05)
        w2 = round(1 - w1, 2)
        st.caption(f"Weight on suitability (w2) = {w2}")

    if year > last_year:
        st.markdown('<div class="note">This year is after the data ends: the ranking uses each crop\'s average '
                    'climate and its latest actual yield as the previous-year yield (a scenario, not real '
                    'weather).</div>', unsafe_allow_html=True)

    table = utils.recommend(model, df, country, int(year), w1, w2)
    if len(table) == 0:
        st.warning("No crops with data for this country and year.")
        return

    max_score = table["Score"].max()
    for i in range(len(table)):
        r = table.iloc[i]
        medal = MEDALS[i] if i < len(MEDALS) else "•"
        width = 100 * r["Score"] / max_score if max_score > 0 else 0
        st.markdown(
            f"""
            <div class="rank-card" style="animation-delay:{i * 0.12}s">
              <div class="title">{medal} {utils.crop_label(r['Crop'])}
                <span style="float:right;color:{utils.SOIL_BROWN}">Score {r['Score']:.2f}</span></div>
              <div class="stats">Predicted yield <b>{r['Predicted yield (t/ha)']:.2f} t/ha</b> ·
                 Relative yield <b>{r['Relative yield']:.2f}</b> · Suitability <b>{r['Suitability']:.2f}</b></div>
              <div class="score-bar"><div class="score-fill" style="width:{width:.0f}%"></div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    top = table.iloc[0]
    reason = "its predicted yield is high compared with the crop's normal yield" \
        if w1 * top["Relative yield"] >= w2 * top["Suitability"] else "its climate and soil suit it best"
    st.success(f"**{top['Crop']}** is the top choice for {country} in {year}: {reason} "
               f"(relative yield {top['Relative yield']:.2f}, suitability {top['Suitability']:.2f}).")

    with st.expander("Table"):
        st.dataframe(table.round(2), width="stretch", hide_index=True)
    st.caption("Only crops that have data in this country are listed.")
