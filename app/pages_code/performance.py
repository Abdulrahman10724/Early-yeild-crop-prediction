"""Model performance page: everything here is read from model.pkl (computed in the notebook)."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils


def show():
    model = utils.load_model()
    reg = model["reg_table"]
    clf = model["clf_table"]
    tp = model["test_pred"]

    st.header("📊 Model performance")
    st.caption(f"Chronological split: train ≤ {model['train_end']}, validation "
               f"{model['train_end'] + 1}–{model['val_end']}, test {model['val_end'] + 1} onwards. "
               "Final models are trained on train + validation and scored on the test years.")

    # ---------- regression
    st.subheader("📈 Regression (yield in t/ha)")
    c1, c2 = st.columns([1, 1.3])
    with c1:
        st.dataframe(reg, width="stretch", hide_index=True)
        best = reg.sort_values("R2", ascending=False).iloc[0]
        utils.count_up_cards([
            {"icon": "🎯", "value": best["R2"], "decimals": 3, "label": f"Best R² ({best['Model']})"},
            {"icon": "📏", "value": best["MAE"], "decimals": 3, "label": "MAE (t/ha)", "color": utils.WHEAT_GOLD},
        ], height=150)
    with c2:
        long = reg.melt(id_vars="Model", var_name="Metric", value_name="Value")
        fig = px.bar(long, x="Metric", y="Value", color="Model", barmode="group", text="Value",
                     color_discrete_sequence=[utils.WHEAT_GOLD, utils.SOIL_BROWN, utils.FRESH_GREEN])
        fig.update_layout(height=340, plot_bgcolor="white", legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch")

    model_col = st.radio("Actual vs predicted for", ["pred_rf", "pred_lr", "pred_dt"], horizontal=True,
                         format_func=lambda c: {"pred_rf": "Random Forest", "pred_lr": "Linear Regression",
                                                "pred_dt": "Decision Tree"}[c])
    fig = px.scatter(tp, x="yield_tonnes_ha", y=model_col, color="crop", hover_name="country",
                     hover_data=["year"], color_discrete_map=utils.CROP_COLORS,
                     labels={"yield_tonnes_ha": "Actual yield (t/ha)", model_col: "Predicted yield (t/ha)"})
    top = max(tp["yield_tonnes_ha"].max(), tp[model_col].max()) * 1.05
    fig.add_trace(go.Scatter(x=[0, top], y=[0, top], mode="lines", name="Perfect",
                             line=dict(color="#c62828", dash="dash")))
    fig.update_layout(height=450, plot_bgcolor="white")
    st.plotly_chart(fig, width="stretch")

    # ---------- classification
    st.subheader("🏷️ Classification (High / Medium / Low)")
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.dataframe(clf, width="stretch", hide_index=True)
        st.caption("Precision, recall and F1 are macro averages.")
        counts = tp["yield_class"].value_counts()
        st.markdown(
            f'<div class="note">The test set is mostly <b>High</b> ({counts.get("High", 0)} of {len(tp)} rows) '
            "because yields trend upward over time while the thresholds come from older train years. "
            "That is why Logistic Regression gets good accuracy but a low F1: it predicts mostly High.</div>",
            unsafe_allow_html=True)
    with c2:
        order = ["Low", "Medium", "High"]
        fig = px.imshow(model["cm"], x=order, y=order, text_auto=True, color_continuous_scale="Greens",
                        labels=dict(x="Predicted", y="Actual", color="Rows"))
        fig.update_layout(title="Random Forest confusion matrix (test)", height=380)
        st.plotly_chart(fig, width="stretch")

    # ---------- feature importance
    st.subheader("🌟 Feature importance (Random Forest)")
    with_lag = st.toggle("Include prev_yield and year", value=True)
    if with_lag:
        imp = model["imp"]
        share = imp.get("prev_yield", 0) * 100
        st.markdown(f'<div class="note"><b>prev_yield</b> alone carries {share:.0f}% of the importance.</div>',
                    unsafe_allow_html=True)
    else:
        imp = model["imp2"]
        st.markdown(f'<div class="note">Without prev_yield and year the Random Forest test R² is '
                    f'<b>{model["r2_no_lag"]}</b>, so climate, soil and the country/crop columns still '
                    'explain a lot.</div>', unsafe_allow_html=True)
    top15 = imp.head(15).iloc[::-1]
    fig = px.bar(x=top15.values, y=top15.index, orientation="h", text=[f"{v:.3f}" for v in top15.values],
                 labels={"x": "Importance", "y": ""}, color_discrete_sequence=[utils.FRESH_GREEN])
    fig.update_traces(textposition="outside")
    fig.update_layout(height=470, plot_bgcolor="white")
    st.plotly_chart(fig, width="stretch")

    # ---------- leave-one-country-out
    st.subheader("🌍 New-country test (leave-one-country-out)")
    loco = model["loco_table"]
    c1, c2 = st.columns([1, 1.4])
    with c1:
        st.dataframe(loco, width="stretch", hide_index=True, height=420)
    with c2:
        long = loco.melt(id_vars="Country", var_name="Model", value_name="R2")
        fig = px.bar(long, x="R2", y="Country", color="Model", barmode="group", orientation="h",
                     color_discrete_sequence=[utils.FRESH_GREEN, utils.SOIL_BROWN])
        fig.add_vline(x=0, line_color="#555")
        fig.update_layout(height=620, plot_bgcolor="white", legend=dict(orientation="h", y=-0.1),
                          yaxis=dict(categoryorder="category descending"))
        st.plotly_chart(fig, width="stretch")
    st.markdown('<div class="note">Each country is removed from training and then predicted. The model works '
                'well on a new country <b>only when its previous-year yield is known</b>; without it, R² drops '
                'a lot and can go below 0 (worse than predicting the average).</div>', unsafe_allow_html=True)
