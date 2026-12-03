"""Pydantic v2 request and response schemas for prediction endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import TeamLiteral


def overs_to_balls(overs: float) -> int:
    """Convert cricket overs notation (e.g. 12.4 -> 76 legal balls)."""
    whole = int(overs)
    balls_part = round((overs - whole) * 10)
    return whole * 6 + balls_part


class FeatureFamilyAttribution(BaseModel):
    """Grouped SHAP attribution for one feature family."""

    family: str
    impact: float
    direction: Literal["positive", "negative", "neutral"]


class ExplainabilitySummary(BaseModel):
    """SHAP-based explanation grouped by feature family."""

    method: str = "SHAP TreeExplainer (grouped by feature family)"
    disclaimer: str = (
        "Model feature attributions show how inputs shifted the prediction; "
        "attribution is not real-world causation."
    )
    plain_language_summary: str
    family_attributions: list[FeatureFamilyAttribution]


class PreMatchRequest(BaseModel):
    """Pre-match win probability request."""

    team1: TeamLiteral
    team2: TeamLiteral
    venue: str = Field(..., min_length=2, max_length=150)
    is_impact_player_era: bool = True

    @model_validator(mode="after")
    def validate_distinct_teams(self) -> PreMatchRequest:
        if self.team1 == self.team2:
            raise ValueError("team1 and team2 must be different franchises.")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "is_impact_player_era": True,
            }
        }
    }


class PostTossRequest(PreMatchRequest):
    """Post-toss win probability request."""

    toss_winner: TeamLiteral
    toss_decision: Literal["bat", "field"]

    @model_validator(mode="after")
    def validate_toss_winner(self) -> PostTossRequest:
        if self.toss_winner not in (self.team1, self.team2):
            raise ValueError("toss_winner must be either team1 or team2.")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "is_impact_player_era": True,
                "toss_winner": "Mumbai Indians",
                "toss_decision": "field",
            }
        }
    }


class LiveChaseRequest(BaseModel):
    """Live second-innings chase win probability request."""

    batting_team: TeamLiteral
    bowling_team: TeamLiteral
    venue: str = Field(..., min_length=2, max_length=150)
    target: int = Field(..., ge=2, le=400)
    current_score: int = Field(..., ge=0, le=399)
    overs: float = Field(..., ge=0.0, le=20.0)
    wickets_lost: int = Field(..., ge=0, le=10)
    runs_last_12_balls: int = Field(default=14, ge=0, le=72)
    runs_last_30_balls: int = Field(default=38, ge=0, le=180)
    wickets_last_30_balls: int = Field(default=1, ge=0, le=10)
    is_impact_player_era: bool = True

    @model_validator(mode="after")
    def validate_live_state(self) -> LiveChaseRequest:
        if self.batting_team == self.bowling_team:
            raise ValueError("batting_team and bowling_team must be different franchises.")
        if self.current_score >= self.target:
            raise ValueError("current_score must be strictly below target for an active chase.")

        whole_overs = int(self.overs)
        balls_frac = round((self.overs - whole_overs) * 10)
        if balls_frac < 0 or balls_frac > 5 or (whole_overs == 20 and balls_frac > 0):
            raise ValueError("overs must be valid cricket notation (0.0 to 20.0, balls .0-.5).")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "batting_team": "Royal Challengers Bengaluru",
                "bowling_team": "Kolkata Knight Riders",
                "venue": "M Chinnaswamy Stadium, Bengaluru",
                "target": 185,
                "current_score": 112,
                "overs": 12.4,
                "wickets_lost": 3,
                "runs_last_12_balls": 18,
                "runs_last_30_balls": 45,
                "wickets_last_30_balls": 1,
                "is_impact_player_era": True,
            }
        }
    }


class PredictionResponse(BaseModel):
    """Standardised prediction response with calibrated probabilities and XAI."""

    prediction_id: str | None = None
    model_name: str
    model_version: str
    team_a: str
    team_b: str
    team_a_win_probability: float = Field(..., ge=0.0, le=1.0)
    team_b_win_probability: float = Field(..., ge=0.0, le=1.0)
    confidence_label: Literal["Low", "Moderate", "High"]
    computed_state: dict[str, float | int | str]
    explainability: ExplainabilitySummary
    history_saved: bool = False
