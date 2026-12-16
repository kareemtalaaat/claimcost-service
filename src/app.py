"""Streamlit demo for the claim cost model.

    streamlit run src/app.py

Two modes: score locally with the saved model (default, no service needed) or
call the FastAPI service when it is running. The API mode has a timeout and a
clear message when the service is down or rejects the input.
"""

from __future__ import annotations

import json

import joblib
import pandas as pd
import requests
import streamlit as st

from src.config import load_config, resolve

TIMEOUT_SECONDS = 5


@st.cache_resource
def load_model():
    """Load the model once per session, not on every interaction."""
    cfg = load_config()
    return joblib.load(resolve(cfg["paths"]["model_path"]))


@st.cache_data
def load_metrics() -> dict:
    cfg = load_config()
    return json.loads(resolve(cfg["paths"]["metrics_path"]).read_text())


def main() -> None:
    st.set_page_config(page_title="ClaimCost Estimator", page_icon="🚗")
    st.title("ClaimCost Estimator")
    st.caption("Guided project: a tested, containerised claim cost API with a demo.")

    metrics = load_metrics()
    st.write(f"Typical error on unseen policies: **{metrics['test']['mae_egp']:,.0f} EGP** "
             f"(test MAE, {metrics['chosen_model']} model).")

    mode = st.radio("Score with", ["the saved model (local)", "the FastAPI service"],
                    horizontal=True)

    with st.form("policy"):
        driver_age = st.slider("Driver age", 18, 80, 35)
        vehicle_age = st.slider("Vehicle age (years)", 0, 25, 4)
        mileage = st.slider("Annual mileage (km)", 1000, 60000, 15000, step=500)
        prior_claims = st.slider("Prior claims", 0, 6, 1)
        vehicle_type = st.selectbox("Vehicle type", ["sedan", "suv", "van"])
        submitted = st.form_submit_button("Estimate")

    if not submitted:
        return

    payload = {
        "driver_age": driver_age,
        "vehicle_age_years": vehicle_age,
        "annual_mileage_km": mileage,
        "prior_claims": prior_claims,
        "vehicle_type": vehicle_type,
    }

    if mode.startswith("the saved"):
        model = load_model()
        cost = float(model.predict(pd.DataFrame([payload]))[0])
        st.metric("Estimated claim cost", f"{max(0.0, cost):,.0f} EGP")
        st.caption(f"Give or take about {metrics['test']['mae_egp']:,.0f} EGP on average.")
        return

    try:
        response = requests.post("http://localhost:8000/predict", json=payload,
                                 timeout=TIMEOUT_SECONDS)
    except requests.exceptions.RequestException:
        st.error("The service did not answer. Start it with "
                 "`uvicorn src.api:app --port 8000` and try again.")
        return
    if response.status_code == 422:
        st.error("The service rejected the input. Check the ranges in the form.")
        st.json(response.json())
        return
    if response.status_code != 200:
        st.error(f"The service answered {response.status_code}.")
        return
    body = response.json()
    st.metric("Estimated claim cost (from the API)", f"{body['estimated_cost_egp']:,.0f} EGP")
    st.caption(f"Give or take about {metrics['test']['mae_egp']:,.0f} EGP on average.")


if __name__ == "__main__":
    main()
