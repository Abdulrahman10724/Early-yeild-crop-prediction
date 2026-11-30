# Early Crop Yield Prediction and Recommendation

Abdul Rahman (25K-2508), Shahmir Shahid (25K-2510) · Introduction to Data Science, FAST University Karachi

A machine-learning decision-support system for 20 countries and 4 crops (Maize, Rice, Soya beans, Wheat):

1. **Regression:** predict crop yield (t/ha) at country level.
2. **Classification:** label yield High / Medium / Low (per country-crop thresholds from train years).
3. **Recommendation:** rank crops for a country and year by `0.6 × relative yield + 0.4 × suitability`.

Data: FAOSTAT (yield, area), NASA POWER (season climate), SoilGrids (soil), Ecocrop (crop ranges).
The analysis is in `yield_project.ipynb`.

## Streamlit UI

The app is in `app/`. It loads `app/model.pkl` and `app/model_data.csv`, which are written by the
last cell of `yield_project.ipynb` (re-run the notebook to refresh them; the app never retrains).

Pages: Home, Data Explorer, Predict, Recommendation, Model Performance, About.

### Run locally

From the project folder:

```
pip install -r app/requirements.txt
streamlit run app/app.py
```

Then open http://localhost:8501.

`model.pkl` was saved with scikit-learn 1.9.1, so `requirements.txt` pins that version.
If you re-run the notebook with another scikit-learn version, change the pin to match.

### Deploy on Streamlit Community Cloud (optional)

1. Push the repo to GitHub (with `app/model.pkl` and `app/model_data.csv`).
2. On share.streamlit.io choose **New app**, pick this repo and branch, and set the main file to `app/app.py`.
3. Streamlit Cloud installs `app/requirements.txt` automatically; the theme comes from `.streamlit/config.toml`.
