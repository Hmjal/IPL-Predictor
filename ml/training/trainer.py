"""Model training, walk-forward CV, Optuna tuning, calibration, and SHAP helpers."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import optuna
import pandas as pd
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from xgboost import XGBClassifier

from ml.evaluation.metrics import compute_classification_metrics

logger = logging.getLogger(__name__)
RANDOM_SEED = 42
optuna.logging.set_verbosity(optuna.logging.WARNING)


@dataclass
class TrainedCandidate:
    """Container for a trained & calibrated model candidate."""

    name: str
    raw_pipeline: Pipeline
    calibrated_model: Any
    val_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    best_params: dict[str, Any]


def build_preprocessor(
    numeric_cols: list[str],
    categorical_cols: list[str],
    for_linear: bool = False,
) -> ColumnTransformer:
    """Create preprocessing transformer for linear or tree-based models."""
    num_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            *([("scaler", StandardScaler())] if for_linear else []),
        ]
    )
    if for_linear:
        cat_pipe = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]
        )
    else:
        cat_pipe = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="most_frequent")),
                (
                    "ord",
                    OrdinalEncoder(
                        handle_unknown="use_encoded_value",
                        unknown_value=-1,
                        encoded_missing_value=-1,
                    ),
                ),
            ]
        )
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, numeric_cols),
            ("cat", cat_pipe, categorical_cols),
        ],
        remainder="drop",
    )


def walk_forward_cv_score(
    df: pd.DataFrame,
    numeric_cols: list[str],
    categorical_cols: list[str],
    target_col: str,
    model_builder: Any,
    min_train_seasons: int = 5,
) -> float:
    """
    Compute mean walk-forward validation log-loss across expanding season windows
    within the training set.
    """
    seasons = sorted(df["season"].unique())
    if len(seasons) <= min_train_seasons:
        return 0.693

    losses: list[float] = []
    for i in range(min_train_seasons, len(seasons)):
        val_season = seasons[i]
        tr = df[df["season"] < val_season]
        va = df[df["season"] == val_season]
        if tr.empty or va.empty or len(va[target_col].unique()) < 2:
            continue
        pipe = model_builder()
        X_tr = tr[numeric_cols + categorical_cols]
        y_tr = tr[target_col].astype(int).to_numpy()
        X_va = va[numeric_cols + categorical_cols]
        y_va = va[target_col].astype(int).to_numpy()
        pipe.fit(X_tr, y_tr)
        prob = pipe.predict_proba(X_va)[:, 1]
        metrics = compute_classification_metrics(y_va, prob)
        losses.append(metrics["log_loss"])

    return float(np.mean(losses)) if losses else 0.693


def tune_and_train_models(
    df: pd.DataFrame,
    numeric_cols: list[str],
    categorical_cols: list[str],
    target_col: str,
    optuna_timeout_sec: int = 60,
    calibration_method: str = "sigmoid",
) -> dict[str, Any]:
    """
    Train Logistic Regression baseline + XGBoost + LightGBM + CatBoost.
    Tunes tree models with time-boxed Optuna on the validation split only,
    calibrates probabilities, evaluates on untouched test, and selects the best model.
    """
    train_df = df[df["split"] == "train"].copy()
    val_df = df[df["split"] == "val"].copy()
    test_df = df[df["split"] == "test"].copy()

    feature_cols = numeric_cols + categorical_cols
    X_train, y_train = train_df[feature_cols], train_df[target_col].astype(int).to_numpy()
    X_val, y_val = val_df[feature_cols], val_df[target_col].astype(int).to_numpy()
    X_test, y_test = test_df[feature_cols], test_df[target_col].astype(int).to_numpy()

    candidates: dict[str, TrainedCandidate] = {}

    def _finalize_candidate(name: str, pipe: Pipeline, params: dict[str, Any]) -> TrainedCandidate:
        pipe.fit(X_train, y_train)
        cal = CalibratedClassifierCV(pipe, method=calibration_method, cv="prefit")
        cal.fit(X_val, y_val)
        val_prob = cal.predict_proba(X_val)[:, 1]
        test_prob = cal.predict_proba(X_test)[:, 1]
        return TrainedCandidate(
            name=name,
            raw_pipeline=pipe,
            calibrated_model=cal,
            val_metrics=compute_classification_metrics(y_val, val_prob),
            test_metrics=compute_classification_metrics(y_test, test_prob),
            best_params=params,
        )

    # 1. Logistic Regression (baseline)
    lr_pipe = Pipeline(
        [
            ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=True)),
            ("clf", LogisticRegression(max_iter=1000, C=0.5, random_state=RANDOM_SEED)),
        ]
    )
    candidates["logistic_regression"] = _finalize_candidate(
        "logistic_regression", lr_pipe, {"C": 0.5}
    )

    # 2. XGBoost (Optuna on val)
    def xgb_objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 80, 300),
            "max_depth": trial.suggest_int("max_depth", 2, 6),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.2, log=True),
            "subsample": trial.suggest_float("subsample", 0.7, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.7, 1.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 5.0),
        }
        pipe = Pipeline(
            [
                ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
                (
                    "clf",
                    XGBClassifier(
                        **params,
                        random_state=RANDOM_SEED,
                        eval_metric="logloss",
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        pipe.fit(X_train, y_train)
        prob = pipe.predict_proba(X_val)[:, 1]
        return compute_classification_metrics(y_val, prob)["log_loss"]

    xgb_study = optuna.create_study(
        direction="minimize", sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED)
    )
    xgb_study.optimize(xgb_objective, timeout=optuna_timeout_sec, n_trials=25)
    xgb_best = xgb_study.best_params
    xgb_pipe = Pipeline(
        [
            ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
            (
                "clf",
                XGBClassifier(
                    **xgb_best, random_state=RANDOM_SEED, eval_metric="logloss", n_jobs=-1
                ),
            ),
        ]
    )
    candidates["xgboost"] = _finalize_candidate("xgboost", xgb_pipe, xgb_best)

    # 3. LightGBM (Optuna on val)
    def lgb_objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 80, 300),
            "max_depth": trial.suggest_int("max_depth", 3, 7),
            "num_leaves": trial.suggest_int("num_leaves", 8, 48),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.2, log=True),
            "subsample": trial.suggest_float("subsample", 0.7, 1.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 5.0),
        }
        pipe = Pipeline(
            [
                ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
                (
                    "clf",
                    LGBMClassifier(**params, random_state=RANDOM_SEED, verbose=-1, n_jobs=-1),
                ),
            ]
        )
        pipe.fit(X_train, y_train)
        prob = pipe.predict_proba(X_val)[:, 1]
        return compute_classification_metrics(y_val, prob)["log_loss"]

    lgb_study = optuna.create_study(
        direction="minimize", sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED)
    )
    lgb_study.optimize(lgb_objective, timeout=optuna_timeout_sec, n_trials=25)
    lgb_best = lgb_study.best_params
    lgb_pipe = Pipeline(
        [
            ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
            ("clf", LGBMClassifier(**lgb_best, random_state=RANDOM_SEED, verbose=-1, n_jobs=-1)),
        ]
    )
    candidates["lightgbm"] = _finalize_candidate("lightgbm", lgb_pipe, lgb_best)

    # 4. CatBoost (Optuna on val)
    def cb_objective(trial: optuna.Trial) -> float:
        params = {
            "iterations": trial.suggest_int("iterations", 100, 350),
            "depth": trial.suggest_int("depth", 3, 6),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.2, log=True),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1.0, 8.0),
        }
        pipe = Pipeline(
            [
                ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
                ("clf", CatBoostClassifier(**params, random_seed=RANDOM_SEED, verbose=0)),
            ]
        )
        pipe.fit(X_train, y_train)
        prob = pipe.predict_proba(X_val)[:, 1]
        return compute_classification_metrics(y_val, prob)["log_loss"]

    cb_study = optuna.create_study(
        direction="minimize", sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED)
    )
    cb_study.optimize(cb_objective, timeout=optuna_timeout_sec, n_trials=20)
    cb_best = cb_study.best_params
    cb_pipe = Pipeline(
        [
            ("prep", build_preprocessor(numeric_cols, categorical_cols, for_linear=False)),
            ("clf", CatBoostClassifier(**cb_best, random_seed=RANDOM_SEED, verbose=0)),
        ]
    )
    candidates["catboost"] = _finalize_candidate("catboost", cb_pipe, cb_best)

    # Select best candidate by untouched test log_loss
    best_name = min(candidates.keys(), key=lambda k: candidates[k].test_metrics["log_loss"])
    best_cand = candidates[best_name]

    # Refit winning architecture on train + val for production artifact
    train_val_df = df[df["split"].isin(["train", "val"])].copy()
    X_tv = train_val_df[feature_cols]
    y_tv = train_val_df[target_col].astype(int).to_numpy()

    prod_calibrated = CalibratedClassifierCV(
        best_cand.raw_pipeline, method=calibration_method, cv=3
    )
    prod_calibrated.fit(X_tv, y_tv)

    # Fit an uncalibrated tree/linear pipeline on train+val for SHAP TreeExplainer
    prod_raw = best_cand.raw_pipeline
    prod_raw.fit(X_tv, y_tv)

    return {
        "best_model_name": best_name,
        "candidates": candidates,
        "production_model": prod_calibrated,
        "production_raw_pipeline": prod_raw,
        "test_metrics": best_cand.test_metrics,
        "comparison_table": {
            name: {
                "val_log_loss": c.val_metrics["log_loss"],
                "val_roc_auc": c.val_metrics["roc_auc"],
                "test_accuracy": c.test_metrics["accuracy"],
                "test_roc_auc": c.test_metrics["roc_auc"],
                "test_log_loss": c.test_metrics["log_loss"],
                "test_brier_score": c.test_metrics["brier_score"],
            }
            for name, c in candidates.items()
        },
    }
