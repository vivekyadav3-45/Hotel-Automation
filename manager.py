"""Events update state; tick() then compares state with the live rooms and acts."""
import json, os, re
import notice, rooms as alloc
from messages import analyse
from config import minutes, clock, PREASSIGN_MINUTES

class HotelManager:
    def __init__(self, api, override="notice_override.json", log=print):
        self.api, self.override, self.out = api, override, log
        self.now, self.cursor = 360, 0
        self.seen, self.report, self.patches, self.rooms = set(), {}, {}, {}
        self.cancelled, self.departed, self.arrived, self.assigned = set(), set(), {}, {}
        self.gone = set()
        self.messages, self.answered, self.repairs = {}, set(), {}
        self.dirty_since, self.wait_until, self.notices = {}, {}, []
        self.cleaner_free = self.repair_free = 0
        self.bookings_at = None
        self.stats = dict(assigned=0, cleans=0, cleaned=0, repaired=0, escalated=0)

    def log(self, text):
        self.out(f"[{clock(self.now)}] {text}")

    # ---------- reading ----------
    def _get(self, path):
        data = self.api.get(path)
        if data and minutes(data.get("hotel_time")) is not None:
            self.now = minutes(data["hotel_time"])
        return data

    def booking(self, bid):
        b = {**self.report.get(bid, {}), **self.patches.get(bid, {}), "booking_id": bid}
        if bid in self.assigned:
            b["room"] = self.assigned[bid]
        return b

    def all_ids(self):
        return (set(self.report) | set(self.patches)) - self.cancelled - self.departed - self.gone

    def refresh(self):
        data = self._get("/rooms")
        if data is None:
            return False
        self.rooms = {str(r["room"]): r for r in data.get("rooms", [])}
        if self.bookings_at is None or self.now - self.bookings_at >= 30:
            # The API paginates /bookings. Read every page; using only page 1
            # silently hides later bookings from allocation and comment handling.
            first = self._get("/bookings")
            if first is not None:
                combined = list(first.get("bookings", []))
                try:
                    pages = max(1, int(first.get("pages", 1)))
                except (TypeError, ValueError):
                    pages = 1
                for page in range(2, pages + 1):
                    extra = self._get(f"/bookings?page={page}")
                    if extra is None:
                        self.log(f"WARNING: could not read bookings page {page}/{pages}; keeping previous complete report")
                        combined = None
                        break
                    combined.extend(extra.get("bookings", []))
                if combined is not None:
                    self.report = {str(b["booking_id"]): b for b in combined}
                    self.bookings_at = self.now
        return True

    def poll(self):
        while True:
            data = self._get(f"/events?after={self.cursor}")
            if data is None:
                return
            events = data.get("events", [])
            for event in events:
                if event["event_id"] not in self.seen:
                    try:
                        self.handle(event)
                    except Exception as e:
                        self.log(f"CHECK BY HAND: event {event['event_id']} failed: {e!r}")
                    self.seen.add(event["event_id"])
            following = data.get("next", self.cursor)
            moved, self.cursor = following != self.cursor, following
            if len(events) < 50 or not moved:
                return

    def handle(self, event):
        kind, d = event["type"], event.get("data") or {}
        when = minutes(event.get("occurred_at")) or self.now
        bid = str(d.get("booking_id") or (d.get("booking") or {}).get("booking_id"))
        room = str(d.get("room"))
        if kind in ("booking.created", "booking.changed"):
            change = d.get("booking") or d.get("changes") or d.get("changed") or d
            if isinstance(change, dict):
                self.patches.setdefault(bid, {}).update(change)
            self.bookings_at = None if kind == "booking.changed" else self.bookings_at
            self.log(f"{kind} {bid}: {d}")
        elif kind == "booking.cancelled":
            self.cancelled.add(bid); self.arrived.pop(bid, None); self.assigned.pop(bid, None)
            self.log(f"Booking {bid} cancelled")
        elif kind == "guest.arrived":
            self.arrived[bid] = when
            self.gone.discard(bid)
            self.log(f"Guest arrived: {bid}")
        elif kind == "guest.checked_out":
            self.departed.add(bid); self.arrived.pop(bid, None); self.assigned.pop(bid, None)
            self.dirty_since[room] = when
            self.log(f"Checkout {bid}, room {room}")
        elif kind == "message.received":
            self.messages[str(d["message_id"])] = d
        elif kind == "cleaning.finished":
            self.stats["cleaned"] += 1; self.dirty_since.pop(room, None); self.cleaner_free = 0
        elif kind == "repair.finished":
            self.stats["repaired"] += 1; self.repairs.pop(room, None); self.repair_free = 0
        elif kind == "notice":
            self.add_notice(notice.parse(d["text"], when), d["text"])

    def add_notice(self, plan, text):
        self.notices.append(plan)
        self.log(f"!!! NOTICE: {text}")
        self.log(f"!!! PLAN: rooms={plan['rooms']} deadline={clock(plan['deadline'])} until={clock(plan['until'])} "
                 f"empty={plan['empty']} clean={plan['clean']} repair={plan['repair']}")
        self.log("!!! READ IT YOURSELF. If the plan is wrong, write notice_override.json (see README).")
        if plan["repair"]:
            for room in plan["rooms"]:
                self.repairs.setdefault(room, {"due": plan["deadline"], "sent": False})

    def load_override(self):
        if not os.path.exists(self.override):
            return
        try:
            with open(self.override, encoding="utf-8-sig") as f:
                plan = notice.from_override(json.load(f))
        except (ValueError, KeyError, OSError) as e:
            return self.log(f"Override file is invalid: {e!r}")
        if plan not in self.notices:
            self.notices = []
            self.add_notice(plan, "manual override")

    # ---------- acting ----------
    def send(self, key, path, payload):
        """One write, with a pause after rejection. Returns True when accepted."""
        if self.now < self.wait_until.get(key, 0):
            return False
        status, body = self.api.post(path, payload)
        if status == 200:
            return True
        if status == 0:
            self.log(f"DRY RUN would POST {path} {payload}")
            self.wait_until[key] = self.now + 30
            return False
        text = json.dumps(body)
        free = re.search(r"until (\d{1,2}:\d{2})", text)
        self.wait_until[key] = self.now + (10 if status == 409 else 3)
        if free and path == "/clean":
            self.cleaner_free = minutes(free[1])
        if free and path == "/repair":
            self.repair_free = minutes(free[1])
        self.log(f"Rejected {path} {payload}: {status} {text[:150]}")
        if path == "/reply" and status == 409:
            self.answered.add(payload["message_id"])
        return False

    def blocked(self):
        return {r for n in self.notices if n["empty"] and self.now < n["until"] for r in n["rooms"]}

    def assign(self, bid, room, why):
        if self.send(f"assign:{bid}:{room}", "/assign", {"booking_id": bid, "room": room}):
            old = self.booking(bid).get("room")
            self.assigned[bid] = room
            self.stats["assigned"] += 1
            if old and str(old) in self.rooms and self.rooms[str(old)].get("occupied_by"):
                self.rooms[str(old)]["clean"] = False   # corrected by the next /rooms read
            if bid in self.arrived:
                self.rooms[room]["occupied_by"] = bid
                self.arrived.pop(bid)
            self.log(f"{why}: {bid} -> room {room}")

    def occupant(self, room):
        who = str(self.rooms[room].get("occupied_by") or "")
        for bid in self.all_ids():
            if who and who in (bid, str(self.booking(bid).get("guest"))):
                return bid

    def move_for_notices(self):
        for n in self.notices:
            if not n["empty"] or self.now >= n["until"]:
                continue
            for room in n["rooms"]:
                if room not in self.rooms or not self.rooms[room].get("occupied_by"):
                    continue
                bid = self.occupant(room)
                if not bid:
                    self.log(f"CHECK BY HAND: unknown guest in {room}")
                    continue
                b = self.booking(bid)
                due = minutes(b.get("checkout_due"))
                if due and due <= n["deadline"] - 40:
                    continue   # leaves in time anyway, so no move
                held = self.held(bid) | self.blocked()
                new = alloc.choose(self.rooms, b, held) or alloc.choose(self.rooms, b, held, wishes=False)
                if new:
                    self.assign(bid, new, "NOTICE move")
                else:
                    self.log(f"CHECK BY HAND: no room yet for {bid} leaving {room}")

    def held(self, me):
        """Rooms already given to other bookings that are still expected."""
        return {str(self.booking(b)["room"]) for b in self.all_ids() if b != me and self.booking(b).get("room")}

    def upcoming(self):
        """Bookings that need a room: waiting guests first, then arrivals due soon."""
        found = []
        for bid in self.all_ids():
            b = self.booking(bid)
            eta = minutes(b.get("arrival_time"))
            status = str(b.get("status", "")).lower()
            if bid in self.arrived:
                found.append((0, self.arrived[bid], bid))
            elif eta is not None and eta - PREASSIGN_MINUTES <= self.now <= eta + 30 \
                    and not re.search(r"cancel|out|left|in.?house|staying|checked", status):
                found.append((1, eta, bid))
        def order(item):
            kind, when, bid = item
            b = self.booking(bid)
            return kind, when, not b.get("step_free"), not b.get("comment"), bid
        return [bid for *_, bid in sorted(found, key=order)]

    
    def allocate(self):
        for bid in self.upcoming():
            b = self.booking(bid)
            here = bid in self.arrived

            if not b.get("room_type"):
                self.bookings_at = None
                continue

            # Guest is already occupying a room.
            if any(
                r.get("occupied_by") and
                str(r["occupied_by"]) in (bid, str(b.get("guest")))
                for r in self.rooms.values()
            ):
                self.arrived.pop(bid, None)
                continue

            held = self.held(bid) | self.blocked()
            current = str(b.get("room") or "")

            # Keep an existing suitable room.
            if (
                current in self.rooms
                and current not in held
                and alloc.ready(self.rooms[current], b)
                and alloc.suitable(self.rooms[current], b)
            ):
                self.arrived.pop(bid, None)
                continue

            refused = {
                n for n in self.rooms
                if self.now < self.wait_until.get(f"assign:{bid}:{n}", 0)
            }

            # First: respect reservations and guest preferences.
            room = alloc.choose(self.rooms, b, held | refused)

            if not room and here:
                # A guest physically waiting takes priority over
                # reservations for guests who have not arrived yet.
                other_waiting = {
                    str(self.booking(other).get("room"))
                    for other in self.arrived
                    if other != bid and self.booking(other).get("room")
                }

                taken = self.blocked() | refused | other_waiting

                room = alloc.choose(self.rooms, b, taken)

                # After 15 minutes, relax optional comment wishes,
                # but never violate hard room requirements.
                if not room and self.now - self.arrived[bid] >= 15:
                    room = alloc.choose(
                        self.rooms, b, taken, wishes=False
                    )

            # Always attempt allocation before marking the guest missed.
            if room:
                self.assign(
                    bid,
                    room,
                    f"Room allocated (comment: {b.get('comment')!r})"
                )
                continue

            # Only mark the guest missed after the final allocation attempt.
            if here and self.now - self.arrived[bid] >= 30:
                self.arrived.pop(bid, None)
                self.gone.add(bid)
                self.log(f"MISSED guest {bid}: {b}")


    def clean(self):
        busy = sum(bool(r.get("cleaner_inside")) for r in self.rooms.values())
        if self.now < self.cleaner_free:
            return
        urgent = {r: n["deadline"] for n in self.notices if n["clean"] and self.now < n["until"] for r in n["rooms"]}
        waiting = [self.booking(b) for b in self.upcoming()]
        queue = []
        for number, r in self.rooms.items():
            if r.get("clean"):
                self.dirty_since.pop(number, None)
            elif not r.get("occupied_by") and not r.get("cleaner_inside"):
                since = self.dirty_since.setdefault(number, self.now)
                needed = any(alloc.suitable(r, b) for b in waiting)
                queue.append((number not in urgent, not needed, since + 240, number))
        for *_, number in sorted(queue):
            if busy >= 2 or self.now < self.cleaner_free:
                break
            if self.send(f"clean:{number}", "/clean", {"room": number}):
                busy += 1
                self.rooms[number]["cleaner_inside"] = True
                self.stats["cleans"] += 1
                self.log(f"Cleaner sent to {number}")

    def repair(self):
        if self.now < self.repair_free:
            return
        for room, job in sorted(self.repairs.items(), key=lambda x: x[1]["due"]):
            if not job["sent"] and self.send(f"repair:{room}", "/repair", {"room": room}):
                job["sent"] = True
                self.repair_free = self.now + 45
                self.log(f"Repair requested for {room}")
                return

    def reply(self):
        pending = [(("safety" not in analyse(d["text"])[0]), m) for m, d in self.messages.items() if m not in self.answered]
        for _, mid in sorted(pending):
            d = self.messages[mid]
            topics, text, escalate = analyse(d["text"])
            bid = str(d.get("booking_id"))
            if "room_problem" in topics:
                named = re.search(r"\broom ([1-4]0[1-5])\b", d["text"].lower())
                room = (named[1] if named else
                        next((n for n in self.rooms if self.occupant(n) == bid), None) or self.booking(bid).get("room"))
                if room:
                    self.repairs.setdefault(str(room), {"due": self.now + 120, "sent": False})
                else:
                    self.log(f"CHECK BY HAND: which room needs repair for {mid}?")
            if self.send(f"reply:{mid}", "/reply", {"message_id": mid, "text": text, "topics": topics, "escalate": escalate}):
                self.answered.add(mid)
                self.stats["escalated"] += escalate
                self.log(f"Replied {mid} topics={topics} escalate={escalate}")

    def tick(self):
        self.poll()               # events first, so state is current
        if not self.refresh():
            return
        self.load_override()
        self.reply()
        self.move_for_notices()
        self.allocate()
        self.clean()
        self.repair()

    def summary(self):
        s = self.stats
        self.log(f"bookings={len(self.all_ids())} waiting={len(self.arrived)} assigned={s['assigned']} "
                f"cleans sent/done={s['cleans']}/{s['cleaned']} dirty={sum(not r.get('clean') for r in self.rooms.values())} "
                f"repairs open/done={len(self.repairs)}/{s['repaired']} replies={len(self.answered)} "
                f"escalated={s['escalated']} notices={len(self.notices)} failed_requests={self.api.failed}")
