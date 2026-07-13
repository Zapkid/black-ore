"""Parsing helpers for human-formatted numbers in page copy."""

import re

# Matches "$1,234.56", "1,234", "12.5", optionally with a k/M/B suffix.
NUMBER_RE = re.compile(r"\$?\s*(\d[\d,]*(?:\.\d+)?)\s*([kKmMbB])?\b")

_SUFFIX = {"k": 1e3, "m": 1e6, "b": 1e9}

# Anything a currency/number readout should never contain.
BROKEN_OUTPUT_RE = re.compile(r"NaN|Infinity|undefined|null|[eE]\+\d", re.A)


def parse_numbers(text: str) -> list[float]:
    """Extract every human-formatted number from a blob of text."""
    values = []
    for digits, suffix in NUMBER_RE.findall(text):
        value = float(digits.replace(",", ""))
        if suffix:
            value *= _SUFFIX[suffix.lower()]
        values.append(value)
    return values
