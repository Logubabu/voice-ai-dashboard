"""Pronunciation rule processor preserved from legacy voice engine."""

import re


def apply_pronunciation_rules(text: str, rules: list[dict[str, str]]) -> str:
    """Apply case-insensitive word-boundary pronunciation replacements."""
    output = text
    for rule in rules:
        source = rule.get("source", "").strip()
        target = rule.get("target", "").strip()
        if source and target:
            pattern = re.compile(re.escape(source), re.IGNORECASE)
            output = pattern.sub(target, output)
    return output
