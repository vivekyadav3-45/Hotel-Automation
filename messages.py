
import re

PATTERNS = {
    "safety": (
        r"\bsmoke\b|\bfire\b|\bburning\b|"
        r"smell[^.?!]{0,20}gas|gas (smell|leak)|"
        r"\bsparking\b|electric shock|exposed wire|"
        r"broken glass|slipping|slipped|\bfell\b|"
        r"\binjur\w*|\bhurt\b|\bbleeding\b|"
        r"dangerous|unsafe|"
        r"lock[^.?!]{0,25}(broken|not working)|"
        r"(water|leak)[^.?!]{0,35}(socket|electric)|"
        r"intruder|threat|can't breathe|cannot breathe|"
        r"ambulance|carbon monoxide|co alarm"
    ),

    "room_problem": (
        r"\bbroken\b|\bnot working\b|\bis not working\b|"
        r"isn'?t working|doesn'?t (work|flush|lock|close|open)|"
        r"does not (work|flush|lock|close|open)|"
        r"won'?t (work|turn|flush|lock|close|open|drain|start)|"
        r"stopped working|\bleak\b|\bdripping\b|\bblocked\b|"
        r"\bclogged\b|\bfaulty\b|\bcracked\b|"
        r"no (hot )?water|no (power|heating|cooling)|"
        r"very little water|little water|low water pressure|"
        r"no funciona|poca agua|"
        r"ducha.{0,25}(no funciona|rota|poca agua)|"
        r"(grifo|llave).{0,25}(no funciona|roto|rota)|"
        r"(air.?con|air conditioning|ac|heater|shower|toilet|"
        r"tap|faucet|wifi|wi-fi|television|tv).{0,30}"
        r"(broken|faulty|not working|isn't working|stopped|blocked)"
    ),

    "noise": (
        r"\bnoise\b|\bnoisy\b|\bloud\b|\bshouting\b|"
        r"\bbanging\b|\bmusic\b|"
        r"(neighbour|neighbor|guest|room).{0,25}"
        r"(loud|noisy|shouting|music)"
    ),

    "late_arrival": (
        r"(arriv|get(ting)? in|check(ing)?.?in|be there)"
        r"[^.?!]{0,40}\blate\b|"
        r"\blate\b[^.?!]{0,30}(arriv|check)|"
        r"(flight|train)[^.?!]{0,30}(delay|late)"
    ),

    "early_checkin": (
        r"early check|check(ing)?.?in early|"
        r"arriv\w*[^.?!]{0,30}early|early arrival|"
        r"drop[^.?!]{0,20}(bags|luggage)|"
        r"before check.?in|ahead of check.?in|"
        r"couple of hours before check.?in|"
        r"earlier than check.?in|"
        r"get into the room[^.?!]{0,35}(early|before)"
    ),

    "refund": (
        r"\brefund\b|money back|reimburse|compensat|"
        r"charged twice|overcharged|waive"
    ),

    "lost_property": (
        r"\blost (my|the|a|an)\b|"
        r"left (my|a|an|the|behind)|"
        r"\bforgot (my|the|a|an)\b|"
        r"missing (my|wallet|phone|passport|bag|charger|luggage)|"
        r"can't find my|cannot find my|"
        r"can't locate my"
    ),
}

LINES = {
    "safety": (
        "If anyone is in immediate danger, please move away and call "
        "reception or emergency services now. We have flagged this "
        "to a manager as urgent."
    ),

    "room_problem": (
        "We are sorry about the problem in your room and are arranging "
        "a repair visit."
    ),

    "noise": (
        "We are sorry about the noise and will pass this to the team on duty."
    ),

    "late_arrival": (
        "Thank you for letting us know you will be arriving late."
    ),

    "early_checkin": (
        "Early check-in depends on a clean room being available, "
        "so we cannot guarantee it yet."
    ),

    "refund": (
        "Your refund request has been passed to a manager, "
        "who is the only person able to decide it."
    ),

    "lost_property": (
        "We are sorry about your missing item and will ask the team to look for it."
    ),

    "question": (
        "Thank you for your question. Our reception team will confirm "
        "the details with you."
    ),
}


def analyse(text):
    t = (text or "").lower().replace("’", "'")

    topics = [
        name for name, pattern in PATTERNS.items()
        if re.search(pattern, t, re.IGNORECASE)
    ]

    if not topics:
        topics = ["question"]

    elif "?" in t and re.search(
        r"what time|where|do you|is there|how (do|much)",
        t
    ):
        if "question" not in topics:
            topics.append("question")

    reply = " ".join(
        ["Thank you for your message."]
        + [LINES[topic] for topic in topics]
    )

    escalate = bool({"refund", "safety"} & set(topics))

    return topics, reply, escalate
