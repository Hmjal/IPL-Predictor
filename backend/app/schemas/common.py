"""Shared constants and common response schemas."""

from __future__ import annotations

from typing import Literal

CANONICAL_TEAMS: tuple[str, ...] = (
    "Chennai Super Kings",
    "Deccan Chargers",
    "Delhi Capitals",
    "Gujarat Lions",
    "Gujarat Titans",
    "Kochi Tuskers Kerala",
    "Kolkata Knight Riders",
    "Lucknow Super Giants",
    "Mumbai Indians",
    "Pune Warriors India",
    "Punjab Kings",
    "Rajasthan Royals",
    "Rising Pune Supergiant",
    "Royal Challengers Bengaluru",
    "Sunrisers Hyderabad",
)

TeamLiteral = Literal[
    "Chennai Super Kings",
    "Deccan Chargers",
    "Delhi Capitals",
    "Gujarat Lions",
    "Gujarat Titans",
    "Kochi Tuskers Kerala",
    "Kolkata Knight Riders",
    "Lucknow Super Giants",
    "Mumbai Indians",
    "Pune Warriors India",
    "Punjab Kings",
    "Rajasthan Royals",
    "Rising Pune Supergiant",
    "Royal Challengers Bengaluru",
    "Sunrisers Hyderabad",
]
