"""
Trains the phishing-detection Random Forest on the UCI Phishing Websites
dataset, following the same methodology as the original bachelor thesis
(80/20 stratified split, random_state=42) but adding GridSearchCV
hyperparameter tuning on top of the thesis's fixed n_estimators=100 model.

Logistic Regression and Decision Tree are also trained for a side-by-side
comparison report, mirroring the thesis's three-model comparison.

Usage:
    python -m model.train
    (run from the project root so the `features`/`model` packages resolve)

Outputs:
    model/artifacts/random_forest_model.pkl  - the deployed model (joblib)
    model/artifacts/metadata.json            - feature order, metrics, best hyperparameters
    model/artifacts/model_comparison.csv     - LR / DT / RF metrics side by side
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

from features.extractor import APPROXIMATED_FEATURES, FEATURE_ORDER

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "phishing_dataset.arff"
ARTIFACTS_DIR = ROOT / "model" / "artifacts"

RANDOM_STATE = 42


def load_dataset() -> tuple[pd.DataFrame, pd.Series]:
    raw, _ = arff.loadarff(DATA_PATH)
    df = pd.DataFrame(raw)
    for col in df.columns:
        df[col] = df[col].astype(float).astype(int)

    # Reorder columns to match features/extractor.py's FEATURE_ORDER, so the
    # trained model's column order is guaranteed to match what the API feeds it.
    X = df[FEATURE_ORDER]
    y = (df["Result"] == -1).astype(int)  # -1 (phishing) -> 1, 1 (legitimate) -> 0
    return X, y


def evaluate(model, X_test, y_test) -> dict:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    return {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1": f1_score(y_test, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test, y_proba),
    }


def main():
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading dataset from {DATA_PATH} ...")
    X, y = load_dataset()
    print(f"  {len(X)} samples, {X.shape[1]} features, "
          f"class balance: {y.value_counts(normalize=True).round(3).to_dict()}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    # --- Baselines, for the comparison report (mirrors the thesis) ---
    comparison_rows = []

    lr = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    lr.fit(X_train, y_train)
    lr_metrics = evaluate(lr, X_test, y_test)
    lr_cv = cross_val_score(lr, X_train, y_train, cv=cv, scoring="f1")
    comparison_rows.append({"Model": "Logistic Regression", **lr_metrics,
                             "cv_f1_mean": lr_cv.mean(), "cv_f1_std": lr_cv.std()})

    dt = DecisionTreeClassifier(max_depth=10, random_state=RANDOM_STATE)
    dt.fit(X_train, y_train)
    dt_metrics = evaluate(dt, X_test, y_test)
    dt_cv = cross_val_score(dt, X_train, y_train, cv=cv, scoring="f1")
    comparison_rows.append({"Model": "Decision Tree", **dt_metrics,
                             "cv_f1_mean": dt_cv.mean(), "cv_f1_std": dt_cv.std()})

    # --- Random Forest with GridSearchCV hyperparameter tuning ---
    print("\nRunning GridSearchCV for Random Forest (this can take a couple of minutes)...")
    param_grid = {
        "n_estimators": [100, 200, 300],
        "max_depth": [None, 10, 20, 30],
        "min_samples_split": [2, 5, 10],
        "min_samples_leaf": [1, 2, 4],
        "max_features": ["sqrt", "log2"],
    }
    base_rf = RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1)
    grid = GridSearchCV(
        base_rf, param_grid, cv=cv, scoring="f1", n_jobs=-1, verbose=1,
    )
    grid.fit(X_train, y_train)
    rf = grid.best_estimator_
    print(f"Best params: {grid.best_params_}")

    rf_metrics = evaluate(rf, X_test, y_test)
    rf_cv = cross_val_score(rf, X_train, y_train, cv=cv, scoring="f1")
    comparison_rows.append({"Model": "Random Forest (GridSearchCV)", **rf_metrics,
                             "cv_f1_mean": rf_cv.mean(), "cv_f1_std": rf_cv.std()})

    print(f"\n{'Model':<30} {'Accuracy':>9} {'Precision':>10} {'Recall':>8} {'F1':>8} {'ROC-AUC':>8}")
    print("-" * 78)
    for row in comparison_rows:
        print(f"{row['Model']:<30} {row['accuracy']:>9.4f} {row['precision']:>10.4f} "
              f"{row['recall']:>8.4f} {row['f1']:>8.4f} {row['roc_auc']:>8.4f}")

    # --- Persist artifacts ---
    model_path = ARTIFACTS_DIR / "random_forest_model.pkl"
    joblib.dump(rf, model_path, compress=3)
    print(f"\nSaved model to {model_path}")

    comparison_df = pd.DataFrame(comparison_rows)
    comparison_df.to_csv(ARTIFACTS_DIR / "model_comparison.csv", index=False)

    feature_importances = dict(zip(FEATURE_ORDER, rf.feature_importances_.round(5).tolist()))
    feature_importances = dict(
        sorted(feature_importances.items(), key=lambda kv: kv[1], reverse=True)
    )

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "UCI Phishing Websites Dataset (11055 samples, 30 attributes)",
        "feature_order": FEATURE_ORDER,
        "approximated_features": APPROXIMATED_FEATURES,
        "label_encoding": {"0": "legitimate", "1": "phishing"},
        "train_test_split": {"test_size": 0.2, "random_state": RANDOM_STATE, "stratify": True},
        "best_params": grid.best_params_,
        "test_metrics": rf_metrics,
        "cv_f1_mean": rf_cv.mean(),
        "cv_f1_std": rf_cv.std(),
        "feature_importances": feature_importances,
        "sklearn_class": "RandomForestClassifier",
    }
    with open(ARTIFACTS_DIR / "metadata.json", "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)
    print(f"Saved metadata to {ARTIFACTS_DIR / 'metadata.json'}")
    print(f"Saved model comparison to {ARTIFACTS_DIR / 'model_comparison.csv'}")


if __name__ == "__main__":
    main()
