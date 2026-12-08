"""Turns a plain-English notice into restrictions. notice_override.json can replace the parse."""
import re
from config import minutes

NUMBERS = {"one": 1, "an": 1, "a": 1, "two": 2, "three": 3, "four": 4}

def _time(match):
    if not match:
        return None
    hour, minute, half = int(match[1]), int(match[2] or 0), match[3]
    if half == "pm" and hour < 12:
        hour += 12
    return hour * 60 + minute

def parse(text, now):
    t = text.lower()
    rooms = set(re.findall(r"\b[1-4]0[1-5]\b", t))
    for m in re.finditer(r"floor ([1-4])\b", t):
        rooms |= {f"{m[1]}0{i}" for i in range(1, 6)}
    at = r"\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?"
    deadline = _time(re.search(r"\b(?:by|before|no later than|at)" + at, t))
    until = _time(re.search(r"\b(?:until|till)" + at, t))
    d = re.search(r"\bfor (\d+|one|an|a|two|three|four) (hour|minute)", t)
    if d and until is None and deadline is not None:
        amount = int(d[1]) if d[1].isdigit() else NUMBERS[d[1]]
        until = deadline + amount * (60 if d[2] == "hour" else 1)
    return {"rooms": sorted(rooms), "deadline": deadline if deadline is not None else now + 60,
            "until": until if until is not None else 24 * 60,
            "clean": bool(re.search(r"clean", t)),
            "repair": bool(re.search(r"repair|fix\b|fixed", t)),
            "empty": bool(re.search(r"empty|vacat|move|evacuat|nobody|no one|not be used|out of (use|service)|clos", t)),
            "understood": bool(rooms) and deadline is not None}

def from_override(data):
    return {"rooms": [str(r) for r in data["rooms"]], "deadline": minutes(data["deadline"]),
            "until": minutes(data.get("until")) or 24 * 60, "clean": data.get("clean", True),
            "repair": data.get("repair", False), "empty": data.get("empty", True), "understood": True}
