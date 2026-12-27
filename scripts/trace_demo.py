#!/usr/bin/env python3
"""Create one successful and one intentionally failed LangSmith trace.

Set LANGCHAIN_API_KEY and LANGCHAIN_TRACING_V2=true before running. The failed trace
is intentional and is labelled as such in its tags; it is not a production failure.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
os.environ.setdefault("LANGCHAIN_PROJECT", "voice-ai-agent")

from langsmith import traceable

from app.simulation import TEST_CASES, run_case


@traceable(name="voice_ai_agent_successful_case_3", run_type="chain", tags=["voice-ai-agent", "successful-trace"])
def successful_trace():
    return run_case(TEST_CASES[2])


@traceable(name="voice_ai_agent_intentional_failed_trace", run_type="chain", tags=["voice-ai-agent", "failed-trace", "intentional"])
def failed_trace():
    case = dict(TEST_CASES[0])
    case["id"] = "intentional-failure"
    case["simulate_failure"] = True
    return run_case(case)


def main() -> None:
    if not os.getenv("LANGCHAIN_API_KEY"):
        print("LangSmith credentials are not set. No official traces were created.")
        print("Set LANGCHAIN_API_KEY in .env, then rerun this script and export the two traces from LangSmith.")
        return
    successful_trace()
    print("Successful trace submitted for case 3.")
    try:
        failed_trace()
    except RuntimeError as exc:
        print(f"Expected intentional failure: {exc}")
    print("Open the LangSmith project 'voice-ai-agent' and export both traces.")


if __name__ == "__main__":
    main()
