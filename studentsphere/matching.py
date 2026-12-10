"""Shared, deterministic scoring for GradBridge recommendations."""

from __future__ import annotations

import re
from typing import Any


WEIGHTS = {
    "interests": 45,
    "course": 25,
    "strengths": 15,
    "cv_skills": 10,
    "certifications": 5,
}


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").casefold()).strip()


def _overlap(terms: list[str], searchable: str) -> list[str]:
    return [term for term in terms if term and re.search(rf"(?<!\w){re.escape(term)}(?!\w)", searchable)]


def score_recommendation(resource: Any, profile: dict[str, Any]) -> dict[str, Any]:
    """Score one item on a 0-100 scale and explain the strongest matched signals."""
    tags = getattr(resource, "tags", [])
    if hasattr(tags, "all"):
        tags = [tag.name for tag in tags.all()]
    searchable = _normalise(
        " ".join(
            [
                getattr(resource, "title", ""),
                getattr(resource, "description", ""),
                " ".join(str(tag) for tag in tags),
            ]
        )
    )

    signals = {
        "interests": [str(value).casefold().strip() for value in profile.get("interests", [])],
        "course": [str(profile.get("course", "")).casefold().strip()],
        "strengths": [str(value).casefold().strip() for value in profile.get("strengths", [])],
        "cv_skills": [str(value).casefold().strip() for value in profile.get("cv_skills", [])],
        "certifications": [
            str(value).casefold().strip()
            for value in profile.get("certifications", [])
        ],
    }

    reasons = []
    score = 0
    labels = {
        "interests": "Matches your interests",
        "course": "Relevant to your course",
        "strengths": "Builds on your academic strengths",
        "cv_skills": "Uses skills from your CV",
        "certifications": "Connects to your certification goals",
    }
    for signal, terms in signals.items():
        hits = _overlap(list(dict.fromkeys(terms)), searchable)
        if hits:
            score += WEIGHTS[signal]
            reasons.append(f"{labels[signal]}: {', '.join(hits[:3])}")

    return {"score": min(score, 100), "reasons": reasons}


def rank_recommendations(resources: list[Any], profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Return resource/match pairs ranked by score, retaining stable title ordering."""
    ranked = []
    for resource in resources:
        match = score_recommendation(resource, profile)
        ranked.append({"resource": resource, **match})
    return sorted(
        ranked,
        key=lambda item: (-item["score"], getattr(item["resource"], "title", "").casefold()),
    )
