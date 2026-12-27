"""Deterministic, bilingual extraction used by the offline mock model.

The same Pydantic schema is used with a real LangChain chat model when an API key is
provided. Keeping a deterministic model makes the assignment demo reproducible and
free to run in a sandbox.
"""
from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field


class ExtractedDetails(BaseModel):
    appliance_problem: str | None = None
    landmark: str | None = None
    preferred_time_slot: str | None = None
    requested_slot: str | None = None
    cancel_requested: bool = False
    reschedule_requested: bool = False
    unclear: bool = False
    urgent: bool = False
    do_not_call: bool = False
    language: str = "en"
    notes: str = ""


_APPLIANCES = ["AC", "air conditioner", "washing machine", "refrigerator", "fridge", "microwave", "oven", "geyser"]
_TIME_RE = re.compile(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\s*-\s*(?:[01]?\d|2[0-3]):[0-5]\d\b")


def _has(text: str, *needles: str) -> bool:
    return any(n.lower() in text.lower() for n in needles)


def is_urgent(text: str) -> bool:
    return _has(text, "burning smell", "burning", "smoke", "fire", "sparking", "urgent", "जल", "आग", "धुआँ", "चिंगारी")


def is_do_not_call(text: str) -> bool:
    return _has(text, "do not call", "don't call", "do not contact", "na kabhi call", "call मत", "मत बुलाना", "अब कॉल मत")


def is_cancel_request(text: str) -> bool:
    return _has(text, "will not be home", "wont be home", "not be home", "cancel", "radd", "nahi rahunga", "ghar par nahi")


def is_reschedule_request(text: str) -> bool:
    return _has(text, "reschedule", "reschedule please", "baad mein", "baad mein aana", "aage")


def is_unclear(text: str) -> bool:
    return _has(text, "maybe", "perhaps", "sometime", "after lunch", "shayad", "pata nahi", "thodi der baad")


def is_faq_question(text: str) -> bool:
    return _has(text, "how much", "what is the cost", "repair cost", "price", "kitna", "kitna kharcha", "rate", "kimat")


def extract_details(text: str) -> dict[str, Any]:
    """Extract structured JSON from an English or Hindi customer reply."""
    lowered = text.lower()
    result: dict[str, Any] = {
        "appliance_problem": None,
        "landmark": None,
        "preferred_time_slot": None,
        "requested_slot": None,
        "cancel_requested": is_cancel_request(text),
        "reschedule_requested": is_reschedule_request(text),
        "unclear": is_unclear(text),
        "urgent": is_urgent(text),
        "do_not_call": is_do_not_call(text),
        "language": "hi" if (
            any("\u0900" <= ch <= "\u097f" for ch in text)
            or _has(text, "mein", "ke paas", "baje", "nahi", "rahunga", "thanda", "subah", "shaam", "ghar par", "call mat")
        ) else "en",
        "notes": "",
    }

    # Keep the problem phrase, rather than accidentally including the landmark or
    # time slot. Word boundaries are important for the short appliance name "AC".
    problem_text = re.split(r"\s*,\s*|\bnear\b|\blandmark\b", text, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    appliance_found = any(
        (re.search(r"\bAC\b", text, flags=re.IGNORECASE) if appliance == "AC" else appliance.lower() in lowered)
        for appliance in _APPLIANCES
    )
    if appliance_found or _has(text, "paani gir", "water leak", "not cooling", "not working", "burning smell") or result["urgent"]:
        result["appliance_problem"] = problem_text or text.strip()

    # Landmark phrases in both languages.
    landmark_patterns = [
        r"near\s+([^,.!?]+)",
        r"landmark\s*[:\-]?\s*([^,.!?]+)",
        r"gate ke paas",
        r"ke paas",
        r"opposite\s+([^,.!?]+)",
        r"samne",
    ]
    for pattern in landmark_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            result["landmark"] = match.group(1).strip() if match.groups() else match.group(0)
            break

    time_match = _TIME_RE.search(text)
    if time_match:
        result["requested_slot"] = time_match.group(0)
        if not is_cancel_request(text) and not is_unclear(text):
            result["preferred_time_slot"] = time_match.group(0)
    elif _has(text, "after lunch", "dupahar ke baad", "din ke baad"):
        result["preferred_time_slot"] = "din ke baad" if _has(text, "din ke baad", "dupahar ke baad") else "after lunch"
    elif re.search(r"(?:subah\s+)?(?:10|11)\s*baje", text, flags=re.IGNORECASE):
        result["preferred_time_slot"] = re.search(r"(?:subah\s+)?(?:10|11)\s*baje", text, flags=re.IGNORECASE).group(0)
    elif _has(text, "morning", "subah"):
        result["preferred_time_slot"] = "subah" if _has(text, "subah") else "morning"
    elif _has(text, "evening", "shaam"):
        result["preferred_time_slot"] = "shaam" if _has(text, "shaam") else "evening"

    if is_unclear(text) and not result["preferred_time_slot"]:
        result["preferred_time_slot"] = "unclear"
    if _has(text, "full", "bhara hua", "uplabdh nahi"):
        result["notes"] = "Customer reports that the requested slot is full."
    return result


def details_model_json() -> str:
    """Schema example used in prompts and README."""
    return ExtractedDetails().model_dump_json(indent=2)


Field  # keep pydantic imported for schema documentation in older LangChain versions
