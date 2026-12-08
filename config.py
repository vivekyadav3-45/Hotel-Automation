import re
BASE_URL = "https://ai-interview.azzurrohotels.com:3007/api/hotel/v1"
POLL_SECONDS = 1.5
MIN_GAP = 0.25            # at most 4 requests/second (limit is 5)
PREASSIGN_MINUTES = 60
SIZE = {"single": 1, "double": 2, "family": 3}

def minutes(value):
    """'17:08' or '...T17:08:00' -> minutes after midnight, else None."""
    m = re.search(r"(\d{1,2}):(\d{2})", str(value or ""))
    return int(m[1]) * 60 + int(m[2]) if m else None

def clock(m):
    return "--:--" if m is None else f"{m // 60:02d}:{m % 60:02d}"
