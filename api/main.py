"""
FastAPI application exposing the phishing-URL Random Forest model.

Run from the project root:
    python run.py
or:
    python -m uvicorn api.main:app --reload
"""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.schemas import FeatureContribution, HealthResponse, PredictRequest, PredictResponse
from features.extractor import APPROXIMATED_FEATURES, FEATURE_ORDER, URLFeatureExtractor

logger = logging.getLogger("phishing_api")

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "model" / "artifacts" / "random_forest_model.pkl"
METADATA_PATH = ROOT / "model" / "artifacts" / "metadata.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield


app = FastAPI(
    title="Phishing URL Detector API",
    description=(
        "Random Forest phishing-URL classifier built on the UCI Phishing "
        "Websites Dataset, extending the bachelor thesis "
        "\"Primjena mašinskog učenja u detekciji phishing napada\" into a "
        "real-time REST API."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the browser extension (and local dev tools) to call the API from any origin.
# Tighten allow_origins to specific extension/site origins before a public deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_state: dict = {"model": None, "metadata": None, "extractor": None}


def load_model() -> None:
    if not MODEL_PATH.exists():
        logger.warning(
            "No trained model found at %s. Run `python -m model.train` first. "
            "The API will start but /predict will return 503 until a model is present.",
            MODEL_PATH,
        )
        return
    _state["model"] = joblib.load(MODEL_PATH)
    if METADATA_PATH.exists():
        with open(METADATA_PATH, "r", encoding="utf-8") as fh:
            _state["metadata"] = json.load(fh)
    _state["extractor"] = URLFeatureExtractor(timeout=5.0, fetch_remote=True)
    logger.info("Model loaded from %s", MODEL_PATH)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    metadata = _state.get("metadata") or {}
    return HealthResponse(
        status="ok",
        model_loaded=_state.get("model") is not None,
        model_trained_at=metadata.get("trained_at"),
    )


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest) -> PredictResponse:
    model = _state.get("model")
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Run `python -m model.train` to generate model/artifacts/random_forest_model.pkl.",
        )

    extractor: URLFeatureExtractor = _state["extractor"]
    try:
        result = extractor.extract(payload.url)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not process URL: {exc}") from exc

    row = pd.DataFrame([result.as_ordered_list()], columns=FEATURE_ORDER)
    proba = model.predict_proba(row)[0]  # [P(legitimate=0), P(phishing=1)]
    legit_p, phish_p = float(proba[0]), float(proba[1])
    predicted_class = 1 if phish_p >= legit_p else 0
    classification = "phishing" if predicted_class == 1 else "legitimate"
    confidence = phish_p if predicted_class == 1 else legit_p

    top_features = _top_feature_contributions(result.features, model)

    return PredictResponse(
        url=result.url,
        classification=classification,
        confidence=round(confidence, 4),
        phishing_probability=round(phish_p, 4),
        legitimate_probability=round(legit_p, 4),
        top_features=top_features,
        notes=result.notes,
    )


# Mounted last so it never shadows /health, /predict, /docs etc. above: Starlette
# tries routes in registration order and this Mount only catches what nothing
# else matched. Serves the plain HTML/CSS/JS UI at http://localhost:8000/.
FRONTEND_DIR = ROOT / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


def _top_feature_contributions(features: dict, model, top_n: int = 8) -> list[FeatureContribution]:
    """
    Approximates each feature's contribution to *this specific* prediction by
    weighting the Random Forest's global feature_importances_ by how
    suspicious that feature's extracted value is for this URL (-1 suspicious,
    0 neutral, 1 legitimate). This is a lightweight stand-in for true
    per-instance attributions (e.g. SHAP values); it highlights features that
    are both influential in general AND currently signalling risk, which is
    what a user wants to see, but it is not a SHAP/LIME explanation.
    """
    importances = dict(zip(FEATURE_ORDER, model.feature_importances_))
    scored = []
    for name in FEATURE_ORDER:
        value = features[name]
        weight = 2.0 if value == -1 else (1.0 if value == 0 else 0.3)
        scored.append((name, importances[name] * weight))
    scored.sort(key=lambda kv: kv[1], reverse=True)

    return [
        FeatureContribution(
            feature=name,
            value=features[name],
            importance=round(float(importances[name]), 5),
            approximated=name in APPROXIMATED_FEATURES,
        )
        for name, _ in scored[:top_n]
    ]
