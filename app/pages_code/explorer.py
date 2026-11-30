"""Data Explorer (EDA) page."""
import plotly.express as px
import streamlit as st

import utils


def show():
    df = utils.load_data()
    st.header("🔎 Data Explorer")

    countries = sorted(df["country"].unique())
    crops = sorted(df["crop"].unique())

    f1, f2 = st.columns([2, 2])
    with f1:
        sel_countries = st.multiselect("Countries", countries, default=["Pakistan"] if "Pakistan" in countries
                                       else countries[:1])
    with f2:
        sel_crops = st.multiselect("Crops", crops, default=crops, format_func=utils.crop_label)

    if len(sel_countries) == 0 or len(sel_crops) == 0:
        st.info("Pick at least one country and one crop.")
        return

    d = df[df["country"].isin(sel_countries) & df["crop"].isin(sel_crops)].copy()
    if len(d) == 0:
        st.warning("No data for this selection (that crop may not be grown in these countries).")
        return

    # ---- yield over time
    st.subheader("📈 Yield over time")
    d["series"] = d["country"] + " · " + d["crop"]
    fig = px.line(d.sort_values("year"), x="year", y="yield_tonnes_ha", color="series", markers=True,
                  labels={"yield_tonnes_ha": "Yield (t/ha)", "year": "Year", "series": ""})
    fig.update_layout(height=420, plot_bgcolor="white", legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch")

    # ---- climate vs yield with a year animation
    st.subheader("🌦️ Climate vs yield (press ▶ to animate through the years)")
    var = st.radio("Climate variable", ["season_rain_mm", "season_t2m", "season_solar"], horizontal=True,
                   format_func=lambda c: utils.NICE_NAMES[c])
    a = df[df["crop"].isin(sel_crops)].sort_values("year")
    st.caption("All countries are shown here so the animation has enough points; selected crops only.")
    pad_x = (a[var].max() - a[var].min()) * 0.05
    fig = px.scatter(
        a, x=var, y="yield_tonnes_ha", color="crop", animation_frame="year", hover_name="country",
        color_discrete_map=utils.CROP_COLORS, size_max=14,
        range_x=[a[var].min() - pad_x, a[var].max() + pad_x], range_y=[0, a["yield_tonnes_ha"].max() * 1.08],
        labels={var: utils.NICE_NAMES[var], "yield_tonnes_ha": "Yield (t/ha)", "crop": "Crop"},
    )
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color="white")))
    fig.update_layout(height=470, plot_bgcolor="white")
    st.plotly_chart(fig, width="stretch")

    # ---- heatmap + boxplot
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🧮 Correlation heatmap")
        num_cols = ["yield_tonnes_ha", "prev_yield", "year", "season_rain_mm", "season_t2m", "season_tmax",
                    "season_tmin", "season_solar", "soil_ph", "soil_clay_pct", "soil_sand_pct", "soil_soc_g_kg",
                    "temp_suit", "ph_suit"]
        corr = d[num_cols].corr().round(2)
        fig = px.imshow(corr, text_auto=True, color_continuous_scale="RdYlGn", zmin=-1, zmax=1, aspect="auto")
        fig.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0))
        fig.update_traces(textfont_size=9)
        st.plotly_chart(fig, width="stretch")
        st.caption("Computed on the current selection. Soil is constant per location, so its correlation "
                   "mostly reflects differences between countries.")
    with c2:
        st.subheader("📦 Yield by crop")
        fig = px.box(d, x="crop", y="yield_tonnes_ha", color="crop", points="all",
                     color_discrete_map=utils.CROP_COLORS,
                     labels={"yield_tonnes_ha": "Yield (t/ha)", "crop": ""})
        fig.update_layout(height=520, showlegend=False, plot_bgcolor="white")
        st.plotly_chart(fig, width="stretch")

    with st.expander("📄 Raw data table (current selection)"):
        show_cols = ["country", "crop", "year", "yield_tonnes_ha", "prev_yield", "area_ha", "location",
                     "season_rain_mm", "season_t2m", "season_tmax", "season_tmin", "season_solar",
                     "soil_ph", "soil_clay_pct", "soil_sand_pct", "soil_soc_g_kg", "temp_suit", "ph_suit",
                     "yield_class"]
        show_cols = [c for c in show_cols if c in d.columns]
        st.dataframe(d[show_cols].sort_values(["country", "crop", "year"]), width="stretch",
                     hide_index=True)
        st.caption(f"{len(d)} rows")
