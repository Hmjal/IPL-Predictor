"""Evaluation metrics, baselines, calibration curves, and bucketed live breakdowns."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_classification_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute full binary classification + calibration metrics."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_prob_arr = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    y_pred = (y_prob_arr >= threshold).astype(int)

    prob_true, prob_pred = calibration_curve(y_true_arr, y_prob_arr, n_bins=10, strategy="uniform")
    cm = confusion_matrix(y_true_arr, y_pred, labels=[0, 1])

    return {
        "n_samples": int(len(y_true_arr)),
        "accuracy": float(accuracy_score(y_true_arr, y_pred)),
        "precision": float(precision_score(y_true_arr, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true_arr, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true_arr, y_pred, zero_division=0)),
        "roc_auc": (
            float(roc_auc_score(y_true_arr, y_prob_arr)) if len(np.unique(y_true_arr)) > 1 else 0.5
        ),
        "log_loss": float(log_loss(y_true_arr, y_prob_arr, labels=[0, 1])),
        "brier_score": float(brier_score_loss(y_true_arr, y_prob_arr)),
        "confusion_matrix": cm.tolist(),
        "calibration_curve": {
            "mean_predicted_prob": [float(x) for x in prob_pred],
            "fraction_of_positives": [float(x) for x in prob_true],
        },
    }


def compute_pre_match_baselines(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """
    Compute simple pre-match baselines on the given split:
    1. Higher Elo team wins
    2. Home team wins (defaults to 0.5 when neutral/both)
    3. Toss winner wins
    """
    y_true = df["team1_won"].astype(int).to_numpy()
    baselines: dict[str, dict[str, Any]] = {}

    # 1. Higher Elo
    elo_prob = 1.0 / (1.0 + 10.0 ** ((df["elo_team2"] - df["elo_team1"]) / 400.0))
    baselines["higher_elo_baseline"] = compute_classification_metrics(y_true, elo_prob.to_numpy())

    # 2. Home team
    home_prob = np.where(
        df["team1_home_advantage"] > df["team2_home_advantage"],
        0.55,
        np.where(df["team2_home_advantage"] > df["team1_home_advantage"], 0.45, 0.5),
    )
    baselines["home_team_baseline"] = compute_classification_metrics(y_true, home_prob)

    # 3. Toss winner
    toss_prob = np.where(df["toss_winner_is_team1"] == 1, 0.52, 0.48)
    baselines["toss_winner_baseline"] = compute_classification_metrics(y_true, toss_prob)

    return baselines


def compute_live_score_baseline(df: pd.DataFrame) -> dict[str, Any]:
    """
    Pure score-based heuristic baseline for live 2nd-innings chase:
    sigmoid of (crr - rrr) + wickets_left adjustment.
    """
    y_true = df["chasing_team_won"].astype(int).to_numpy()
    score_signal = -0.35 * df["rrr_minus_crr"].to_numpy() + 0.15 * (
        df["wickets_left"].to_numpy() - 5.0
    )
    prob = 1.0 / (1.0 + np.exp(-np.clip(score_signal, -10.0, 10.0)))
    return compute_classification_metrics(y_true, prob)


def compute_live_bucketed_metrics(
    df: pd.DataFrame,
    y_prob: np.ndarray,
) -> dict[str, list[dict[str, Any]]]:
    """
    Report live chase model performance by over bucket (1-6, 7-15, 16-20)
    and by wickets remaining bucket (1-3, 4-6, 7-10).
    """
    work = df[["balls_left", "wickets_left", "chasing_team_won"]].copy()
    work["prob"] = y_prob
    work["over_completed"] = (120 - work["balls_left"]) / 6.0

    over_bins = [
        ("Powerplay (0-6)", (work["over_completed"] <= 6.0)),
        ("Middle (7-15)", (work["over_completed"] > 6.0) & (work["over_completed"] <= 15.0)),
        ("Death (16-20)", (work["over_completed"] > 15.0)),
    ]
    wicket_bins = [
        ("7-10 wickets left", work["wickets_left"] >= 7),
        ("4-6 wickets left", (work["wickets_left"] >= 4) & (work["wickets_left"] <= 6)),
        ("0-3 wickets left", work["wickets_left"] <= 3),
    ]

    by_over: list[dict[str, Any]] = []
    for label, mask in over_bins:
        sub = work[mask]
        if len(sub) > 0:
            m = compute_classification_metrics(
                sub["chasing_team_won"].to_numpy(), sub["prob"].to_numpy()
            )
            by_over.append({"bucket": label, **m})

    by_wickets: list[dict[str, Any]] = []
    for label, mask in wicket_bins:
        sub = work[mask]
        if len(sub) > 0:
            m = compute_classification_metrics(
                sub["chasing_team_won"].to_numpy(), sub["prob"].to_numpy()
            )
            by_wickets.append({"bucket": label, **m})

    return {"by_over_bucket": by_over, "by_wickets_remaining": by_wickets}
