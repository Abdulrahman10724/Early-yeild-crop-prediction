"""Recommendation page: rank the crops of a country for a year.

Year with data  -> uses the real recorded climate (exactly like the notebook).
Upcoming year   -> the user answers the model's questions for each crop
                   (last year's yield + season climate), then presses Analyze.
"""
import time

import streamlit as st
from streamlit_lottie import st_lottie

import utils

MEDALS = ["🥇", "🥈", "🥉", "🏅"]


def scenario_form(df, country, year, last_year):
    """Form with the model's inputs for every crop of the country. Returns the answers on submit, else None."""
    crops = utils.crops_of_country(df, country)
    st.markdown(f"##### 📝 Inputs the model needs for {year}")
    st.caption("Each crop has its own location and growing season, so each crop gets its own inputs. "
               "Climate starts at that crop's historical average; previous-year yield starts at the latest "
               f"actual yield ({last_year}). Change anything, then press Analyze.")

    with st.form("rec_form_" + country):
        tabs = st.tabs([utils.crop_label(c) for c in crops])
        answers = {}
        for crop, tab in zip(crops, tabs):
            with tab:
                hist = utils.pair_history(df, country, crop)
                avg = utils.average_climate(df, country, crop)
                soil = utils.get_soil(df, country, crop)
                key = country + "_" + crop
                latest = float(hist["yield_tonnes_ha"].iloc[-1])

                a, b = st.columns([1, 2])
                with a:
                    prev = st.number_input(
                        f"Yield in {year - 1} (t/ha)", min_value=0.0, max_value=30.0, value=round(latest, 2),
                        step=0.05, format="%.2f", key="rec_prev_" + key,
                        help=f"The model needs last year's yield. Real data ends in {last_year} "
                             f"({latest:.2f} t/ha); type your own value for {year - 1} if you have one.")
                with b:
                    st.caption(f"📍 {hist['location'].iloc[0]} · soil pH {soil['soil_ph']:.2f}, "
                               f"clay {soil['soil_clay_pct']:.0f}%, sand {soil['soil_sand_pct']:.0f}%, "
                               f"organic carbon {soil['soil_soc_g_kg']:.1f} g/kg (fixed)")

                cols = st.columns(5)
                climate = {}
                for i, (col, label, lo, hi, step) in enumerate(utils.climate_slider_config(hist)):
                    with cols[i]:
                        climate[col] = st.slider(label, min_value=float(round(lo, 1)), max_value=float(round(hi, 1)),
                                                 value=float(round(avg[col], 1)), step=step,
                                                 key="rec_" + col + "_" + key)
                answers[crop] = (prev, climate)

        submitted = st.form_submit_button("🌱 Analyze", type="primary", width="stretch")

    if submitted:
        return answers
    return None


def show():
    df = utils.load_data()
    model = utils.load_model()

    st.header("🏆 Crop recommendation")
    st.caption("score = w1 × relative yield + w2 × suitability.  Relative yield = predicted yield ÷ the crop's "
               "median yield in train years; suitability = (temperature suitability + pH suitability) / 2.")

    countries = sorted(df["country"].unique())
    first_year = int(df["year"].min())
    last_year = int(df["year"].max())

    c1, c2, c3 = st.columns([2, 1, 2])
    with c1:
        country = st.selectbox("Country", countries, key="rec_country",
                               index=countries.index("Pakistan") if "Pakistan" in countries else 0)
    with c2:
        year = int(st.number_input("Year", min_value=first_year, max_value=last_year + 5, value=last_year,
                                   step=1, key="rec_year",
                                   help=f"Up to {last_year}: real recorded data. After {last_year}: you give the inputs."))
    with c3:
        w1 = st.slider("Weight on yield (w1)", 0.0, 1.0, 0.6, 0.05, key="rec_w1")
        w2 = round(1 - w1, 2)
        st.caption(f"Weight on suitability (w2) = {w2}")

    scenario = None
    if year > last_year:
        st.markdown(f'<div class="note"><b>{year} is an upcoming year.</b> Its real weather and last year\'s '
                    'yield are not known yet, so the model asks you for them below. The result is a '
                    '"what-if" scenario, not a forecast that can be checked yet.</div>', unsafe_allow_html=True)
        answers = scenario_form(df, country, year, last_year)
        if answers is not None:
            holder = st.empty()
            with holder.container():
                st_lottie(utils.load_lottie("loader.json"), height=110, key="rec_loader_" + str(time.time()))
                st.caption("Ranking the crops...")
            time.sleep(1.0)
            holder.empty()
            st.session_state["rec_scenario"] = {"key": (country, year), "answers": answers}

        saved = st.session_state.get("rec_scenario")
        if saved is None or saved["key"] != (country, year):
            st.info("Fill the inputs for each crop and press **Analyze** to see the ranking.")
            return
        scenario = saved["answers"]
    else:
        st.caption(f"Using the real recorded climate and previous-year yield of {year}.")

    table = utils.recommend(model, df, country, year, w1, w2, scenario)
    if len(table) == 0:
        st.warning(f"No data for {country} in {year}. Pick another year.")
        return

    st.subheader(f"Ranking for {country}, {year}")
    max_score = table["Score"].max()
    for i in range(len(table)):
        r = table.iloc[i]
        medal = MEDALS[i] if i < len(MEDALS) else "•"
        width = 100 * r["Score"] / max_score if max_score > 0 else 0
        prev = r["Previous yield (t/ha)"]
        change = (r["Predicted yield (t/ha)"] - prev) / prev * 100 if prev > 0 else 0
        arrow_color = utils.FRESH_GREEN if change >= 0 else "#c62828"
        arrow = "▲" if change >= 0 else "▼"
        st.markdown(
            f"""
            <div class="rank-card" style="animation-delay:{i * 0.12}s">
              <div class="title">{medal} {utils.crop_label(r['Crop'])}
                <span class="badge small {r['Class']}">{r['Class']}</span>
                <span style="float:right;color:{utils.SOIL_BROWN}">Score {r['Score']:.2f}</span></div>
              <div class="stats">Predicted yield <b>{r['Predicted yield (t/ha)']:.2f} t/ha</b>
                 <span style="color:{arrow_color}">({arrow} {abs(change):.1f}% vs {prev:.2f} last year)</span> ·
                 Relative yield <b>{r['Relative yield']:.2f}</b> ·
                 Suitability <b>{r['Suitability']:.2f}</b>
                 (temperature {r['Temp suitability']:.2f}, pH {r['pH suitability']:.2f})</div>
              <div class="score-bar"><div class="score-fill" style="width:{width:.0f}%"></div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    top = table.iloc[0]
    reason = "its predicted yield is high compared with the crop's normal yield" \
        if w1 * top["Relative yield"] >= w2 * top["Suitability"] else "its climate and soil suit it best"
    st.success(f"**{top['Crop']}** is the top choice for {country} in {year}: {reason} "
               f"(relative yield {top['Relative yield']:.2f}, suitability {top['Suitability']:.2f}, "
               f"yield class {top['Class']}).")

    with st.expander("Table"):
        st.dataframe(table.round(2), width="stretch", hide_index=True)
    st.caption("Only crops that have data in this country are listed. High / Medium / Low uses each "
               "country-crop pair's own thresholds from the train years.")
