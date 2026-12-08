"""Room allocation: hard rules first, then guest comment wishes, then smallest room."""
import re
from config import SIZE

def floor_of(room):
    return int(str(room["room"])[0])

def size_of(room):
    return SIZE.get(room.get("type")) or {1: 1, 2: 1, 3: 2, 4: 2, 5: 3}[int(str(room["room"])[-1])]

def comment_rules(comment):
    t = (comment or "").lower()
    rules = {"floors": set(range(1, 5)), "avoid": set(), "want": set(), "min": 1}
    if re.search(r"ground floor|wheelchair|(no|avoid|cannot|can't|can not|unable to)[^.]{0,20}(stairs|steps)|step.?free|crutches|walking (frame|stick)|knee|mobility", t):
        rules["floors"] = {1}
    elif re.search(r"(not|away from)[^.]{0,15}(ground|first) floor", t):
        rules["floors"] -= {1}
    elif re.search(r"top floor", t):
        rules["floors"] = {4}
    elif re.search(r"(high|higher|upper) floor|away from[^.]{0,20}(street|road|traffic)", t):
        rules["floors"] = {3, 4}
    elif re.search(r"low(er)? floor|(afraid|scared) of heights", t):
        rules["floors"] = {1, 2}
    m = re.search(r"floor ([1-4])\b", t)
    if m:
        rules["floors"] = {int(m[1])}
    for m in re.finditer(r"\b([1-4]0[1-5])\b", t):
        before = t[max(0, m.start() - 25):m.start()]
        key = "avoid" if re.search(r"\b(not|avoid|away)\b", before) else "want"
        rules[key].add(m[1])
    # Infer minimum room size from both explicit bed requests and
    # natural-language changes in the number of guests.
    if re.search(
        r"family room|three of us|3 of us|extra bed|three people|3 people|"
        r"three guests|3 guests|two (more )?people joining|two (more )?guests joining",
        t,
    ):
        rules["min"] = 3
    elif re.search(
        r"double bed|bigger bed|larger bed|bigger room|larger room|more space|"
        r"two of us|2 of us|two people|2 people|two guests|2 guests|"
        r"my (partner|wife|husband|sister|brother|friend) (is )?joining|"
        r"(sister|brother|partner|wife|husband|friend) (is )?joining me|"
        r"someone (is )?joining me|another person (is )?joining|"
        r"additional guest|one more guest|one more person",
        t,
    ):
        rules["min"] = 2
    return rules

def suitable(room, booking, wishes=True):
    need = SIZE.get(str(booking.get("room_type")).lower(), 3)
    if booking.get("step_free") and floor_of(room) != 1:
        return False
    if wishes:
        r = comment_rules(booking.get("comment"))
        if floor_of(room) not in r["floors"] or str(room["room"]) in r["avoid"]:
            return False
        need = max(need, r["min"])
    return size_of(room) >= need

def free_for(room, booking):
    who = room.get("occupied_by")
    return not who or str(who) in (str(booking.get("booking_id")), str(booking.get("guest")))

def ready(room, booking):
    return bool(free_for(room, booking) and room.get("clean") and not room.get("cleaner_inside"))

def choose(rooms, booking, excluded=(), wishes=True):
    want = comment_rules(booking.get("comment"))["want"]
    options = [r for n, r in rooms.items()
               if n not in excluded and ready(r, booking) and suitable(r, booking, wishes)]
    options.sort(key=lambda r: (str(r["room"]) not in want, size_of(r),
                                floor_of(r) == 1 and not booking.get("step_free"), str(r["room"])))
    return str(options[0]["room"]) if options else None
