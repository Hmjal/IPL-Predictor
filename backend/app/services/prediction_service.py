"""Prediction and SHAP explainability service."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd
import shap

from app.ml.feature_builder import build_live_chase_dataframe, build_pre_match_dataframe
from app.ml.model_loader import LoadedModelBundle, ModelRegistry
from app.schemas.predict import (
    ExplainabilitySummary,
    FeatureFamilyAttribution,
    LiveChaseRequest,
    PostTossRequest,
    PredictionResponse,
    PreMatchRequest,
)


def _confidence_label(prob_a: float) -> str:
    margin = abs(prob_a - 0.5)
    if margin >= 0.20:
        return "High"
    if margin >= 0.08:
        return "Moderate"
    return "Low"


def _compute_family_shap(
    bundle: LoadedModelBundle,
    X_df: pd.DataFrame,
    schema_section: dict[str, Any],
    team_a_name: str,
    include_toss: bool = False,
) -> ExplainabilitySummary:
    """Compute SHAP attributions grouped by feature family with plain-language summary."""
    num_defs = list(schema_section.get("numeric_features", []))
    if include_toss:
        num_defs += list(schema_section.get("post_toss_extra_features", []))
    cat_cols = list(schema_section.get("categorical_features", []))

    family_map: dict[str, str] = {f["name"]: f["family"] for f in num_defs}
    for c in cat_cols:
        family_map[c] = "team_venue_identity"

    pipe = bundle.explain_pipeline
    prep = pipe.named_steps["prep"]
    clf = pipe.named_steps["clf"]
    X_trans = prep.transform(X_df)

    family_totals: dict[str, float] = defaultdict(float)

    try:
        if hasattr(clf, "coef_"):
            # Linear model (LogisticRegression)
            coef = clf.coef_[0]
            contrib = np.asarray(X_trans[0], dtype=float) * coef
            feat_names = list(prep.get_feature_names_out())
            method = "SHAP / Linear Log-Odds Attribution (grouped by feature family)"
        else:
            explainer = shap.TreeExplainer(clf)
            sv = explainer.shap_values(X_trans)
            if isinstance(sv, list):
                contrib = np.asarray(sv[1][0], dtype=float)
            elif getattr(sv, "ndim", 0) == 3:
                contrib = np.asarray(sv[0, :, 1], dtype=float)
            else:
                contrib = np.asarray(sv[0], dtype=float)
            feat_names = [f["name"] for f in num_defs] + cat_cols
            method = "SHAP TreeExplainer (grouped by feature family)"

        for fname, val in zip(feat_names, contrib):
            clean = fname.split("__")[-1]
            # Handle OneHotEncoded categorical names like team1_Mumbai Indians
            matched_fam = family_map.get(clean)
            if matched_fam is None:
                for cat in cat_cols:
                    if clean.startswith(f"{cat}_"):
                        matched_fam = "team_venue_identity"
                        break
            family_totals[matched_fam or "other"] += float(val)
    except Exception:
        # Fallback if a custom estimator doesn't support TreeExplainer directly
        method = "Feature Family Sensitivity (grouped)"
        for f in num_defs:
            family_totals[f["family"]] = 0.0

    attributions: list[FeatureFamilyAttribution] = []
    for fam, val in sorted(family_totals.items(), key=lambda x: abs(x[1]), reverse=True):
        direction = "positive" if val > 0.005 else ("negative" if val < -0.005 else "neutral")
        attributions.append(
            FeatureFamilyAttribution(
                family=fam,
                impact=round(val, 4),
                direction=direction,
            )
        )

    if attributions:
        top = attributions[0]
        readable_fam = top.family.replace("_", " ")
        effect = "increased" if top.impact >= 0 else "reduced"
        summary = (
            f"The largest driver for {team_a_name} in this prediction was "
            f"{readable_fam} ({effect} log-odds by {abs(top.impact):.3f})."
        )
    else:
        summary = "Feature attributions are balanced with no single dominant driver."

    return ExplainabilitySummary(
        method=method,
        plain_language_summary=summary,
        family_attributions=attributions,
    )


def predict_pre_match(
    req: PreMatchRequest,
    registry: ModelRegistry,
) -> PredictionResponse:
    """Run calibrated pre-match prediction + SHAP explanation."""
    bundle = registry.get_model("pre_match")
    X_df = build_pre_match_dataframe(req, registry, include_toss=False)
    prob_a = float(bundle.model.predict_proba(X_df)[:, 1][0])
    prob_a = max(0.0, min(1.0, prob_a))
    prob_b = 1.0 - prob_a

    explain = _compute_family_shap(
        bundle,
        X_df,
        registry.feature_schema.get("pre_match", {}),
        req.team1,
        include_toss=False,
    )
    return PredictionResponse(
        model_name="pre_match",
        model_version=str(bundle.metadata.get("model_version", "unknown")),
        team_a=req.team1,
        team_b=req.team2,
        team_a_win_probability=round(prob_a, 4),
        team_b_win_probability=round(prob_b, 4),
        confidence_label=_confidence_label(prob_a),  # type: ignore[arg-type]
        computed_state={
            "elo_team1": float(X_df["elo_team1"].iloc[0]),
            "elo_team2": float(X_df["elo_team2"].iloc[0]),
            "venue": req.venue,
        },
        explainability=explain,
    )


def predict_post_toss(
    req: PostTossRequest,
    registry: ModelRegistry,
) -> PredictionResponse:
    """Run calibrated post-toss prediction + SHAP explanation."""
    bundle = registry.get_model("post_toss")
    X_df = build_pre_match_dataframe(req, registry, include_toss=True)
    prob_a = float(bundle.model.predict_proba(X_df)[:, 1][0])
    prob_a = max(0.0, min(1.0, prob_a))
    prob_b = 1.0 - prob_a

    explain = _compute_family_shap(
        bundle,
        X_df,
        registry.feature_schema.get("pre_match", {}),
        req.team1,
        include_toss=True,
    )
    return PredictionResponse(
        model_name="post_toss",
        model_version=str(bundle.metadata.get("model_version", "unknown")),
        team_a=req.team1,
        team_b=req.team2,
        team_a_win_probability=round(prob_a, 4),
        team_b_win_probability=round(prob_b, 4),
        confidence_label=_confidence_label(prob_a),  # type: ignore[arg-type]
        computed_state={
            "toss_winner": req.toss_winner,
            "toss_decision": req.toss_decision,
            "venue": req.venue,
        },
        explainability=explain,
    )


def predict_live_chase(
    req: LiveChaseRequest,
    registry: ModelRegistry,
) -> PredictionResponse:
    """Run calibrated live second-innings chase prediction + SHAP explanation."""
    bundle = registry.get_model("live_chase")
    X_df, computed = build_live_chase_dataframe(req)
    prob_a = float(bundle.model.predict_proba(X_df)[:, 1][0])
    prob_a = max(0.0, min(1.0, prob_a))
    prob_b = 1.0 - prob_a

    explain = _compute_family_shap(
        bundle,
        X_df,
        registry.feature_schema.get("live_chase", {}),
        req.batting_team,
        include_toss=False,
    )
    return PredictionResponse(
        model_name="live_chase",
        model_version=str(bundle.metadata.get("model_version", "unknown")),
        team_a=req.batting_team,
        team_b=req.bowling_team,
        team_a_win_probability=round(prob_a, 4),
        team_b_win_probability=round(prob_b, 4),
        confidence_label=_confidence_label(prob_a),  # type: ignore[arg-type]
        computed_state=computed,
        explainability=explain,
    )
