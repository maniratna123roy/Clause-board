"""Demo provider: prepared scenarios plus a deterministic rewrite for any text."""

import json
import re

from app.ai_providers.base import BaseProvider, ProviderError
from app.core.config import REPO_ROOT

_AI_CASES = REPO_ROOT / "database" / "seed" / "sample_data" / "ai_cases.json"

_REWRITES = (
    (re.compile(r"\baggregate liability\b", re.I), "total liability"),
    (re.compile(r"\bin the aggregate\b", re.I), "in total"),
    (re.compile(r"\bshall not exceed\b", re.I), "must not exceed"),
    (re.compile(r"\bshall\b", re.I), "must"),
    (re.compile(r"\bwill\b", re.I), "must"),
)


def _load_cases() -> dict:
    if _AI_CASES.exists():
        return json.loads(_AI_CASES.read_text(encoding="utf-8"))
    return {"example_selection": "", "scenarios": {}}


class DemoProvider(BaseProvider):
    def __init__(self) -> None:
        self.cases = _load_cases()

    def propose(self, selection_text: str, instruction: str, scenario: str = "NORMAL") -> str:
        scenarios = self.cases.get("scenarios", {})
        spec = scenarios.get(scenario) or {}
        if scenario == "FAILED" or spec.get("error"):
            raise ProviderError("Demo provider failed for this scenario.")
        example = (self.cases.get("example_selection") or "").strip()
        if example and selection_text.strip() == example:
            return spec.get("proposed_text") or examples_text(spec, example)
        proposed = selection_text
        for pattern, replacement in _REWRITES:
            proposed = pattern.sub(replacement, proposed)
        if proposed == selection_text:
            proposed = selection_text.rstrip() + " The parties must confirm this wording."
        if spec.get("proposed_text") and "aggregate liability" in selection_text.lower():
            return spec["proposed_text"]
        return proposed


def examples_text(spec: dict, example: str) -> str:
    return spec.get("proposed_text") or example
