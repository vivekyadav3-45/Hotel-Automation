import io, sys, pathlib, unittest, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import notice, rooms
from api_client import Api
from manager import HotelManager
from messages import analyse

def grid(**changes):
    out = {f"{f}0{i}": {"room": f"{f}0{i}", "occupied_by": None, "clean": True, "cleaner_inside": False,
                       "type": ["single", "single", "double", "double", "family"][i - 1]}
           for f in range(1, 5) for i in range(1, 6)}
    for k, v in changes.items():
        out[k[1:]].update(v)
    return out

class Fake:
    failed = 0
    def __init__(self, events=(), result=(200, {})):
        self.posts, self.events, self.result = [], list(events), result
    def get(self, path):
        return {"events": self.events, "next": "E9"} if "events" in path else None
    def post(self, path, payload):
        self.posts.append((path, payload))
        return self.result

def hotel(**kw):
    h = HotelManager(Fake(**kw), override="none.json", log=lambda s: None)
    h.rooms = grid()
    return h

def ev(i, kind, **data):
    return {"event_id": f"E{i}", "type": kind, "data": data}

def book(kind="single", **kw):
    return {"booking_id": "B1", "guest": "A", "room_type": kind, **kw}

class Tests(unittest.TestCase):
    def test_01_to_03_room_sizes(self):
        for kind, ending in (("single", "1"), ("double", "3"), ("family", "5")):
            self.assertTrue(rooms.choose(grid(), book(kind)).endswith(ending))
    def test_04_step_free(self):
        self.assertEqual(rooms.choose(grid(), book(step_free=True))[0], "1")
    def test_05_comment(self):
        self.assertEqual(rooms.choose(grid(), book(comment="Top floor please"))[0], "4")
    def test_06_no_room(self):
        g = grid()
        for r in g.values(): r["clean"] = False
        self.assertIsNone(rooms.choose(g, book()))
    def test_07_08_cancel_and_checkout(self):
        h = hotel()
        h.handle(ev(1, "booking.cancelled", booking_id="B1"))
        h.handle(ev(2, "guest.checked_out", booking_id="B2", room="201"))
        self.assertIn("B1", h.cancelled); self.assertIn("201", h.dirty_since)
    def test_09_11_two_cleaners_no_duplicates(self):
        h = hotel(); h.rooms = grid(r101={"clean": False}, r102={"clean": False}, r103={"clean": False})
        h.clean(); h.clean()
        self.assertEqual(len(h.api.posts), 2)
    def test_10_19_cleaner_busy_409(self):
        h = hotel(result=(409, {"error": "No cleaner is free until 20:24."}))
        h.rooms = grid(r101={"clean": False}, r102={"clean": False})
        for _ in range(5): h.clean()
        self.assertEqual((len(h.api.posts), h.cleaner_free), (1, 1224))
    def test_12_13_repair(self):
        h = hotel(); h.report = {"B1": book(room="203")}
        h.messages = {"M1": {"booking_id": "B1", "text": "The shower is broken"}}
        h.reply(); h.api.result = (409, {"error": "Busy until 10:00"}); h.repair(); h.repair()
        self.assertEqual([p for p, _ in h.api.posts], ["/reply", "/repair"])
        self.assertEqual(h.repair_free, 600)
    def test_14_refund(self):
        topics, text, esc = analyse("I want a refund")
        self.assertTrue(esc and "refund" in topics and "will refund" not in text)
    def test_15_safety(self):
        topics, _, esc = analyse("I smell smoke in the corridor")
        self.assertTrue(esc and "safety" in topics)
    def test_16_duplicate_message(self):
        h = hotel()
        h.messages = {"M1": {"booking_id": "B1", "text": "Where is breakfast?"}}
        h.reply(); h.reply()
        self.assertEqual(len(h.api.posts), 1)
    def test_17_notice_parse(self):
        n = notice.parse("Rooms 304 and 402 must be empty and clean by 17:08 and stay empty for one hour.", 700)
        self.assertEqual((n["rooms"], n["deadline"], n["until"]), (["304", "402"], 1028, 1088))
    def test_actual_practice_notice_wording(self):
        n = notice.parse(
            "A safety inspector is coming. Rooms 304 and 402 must be empty and clean at 17:08 and stay that way for one hour.",
            14 * 60 + 13,
        )
        self.assertEqual(n["rooms"], ["304", "402"])
        self.assertEqual(n["deadline"], 17 * 60 + 8)
        self.assertEqual(n["until"], 18 * 60 + 8)
        self.assertTrue(n["empty"] and n["clean"] and n["understood"])

    def test_18_relocation(self):
        h = hotel(); h.rooms = grid(r304={"occupied_by": "B1"})
        h.report = {"B1": book("double", room="304")}
        h.add_notice(notice.parse("Room 304 must be empty by 17:08", 700), "t")
        h.move_for_notices()
        new = h.api.posts[0][1]["room"]
        self.assertTrue(new != "304" and new[-1] in "34")
    def test_20_503_backoff(self):
        calls, naps = [], []
        def opener(*a, **k):
            calls.append(1)
            raise urllib.error.HTTPError("u", 503, "x", {}, io.BytesIO(b"{}"))
        Api("k", True, None, opener, naps.append).get("/status")
        self.assertEqual(len(calls), 4); self.assertIn(4.0, naps)
    def test_21_22_string_ids_many_events(self):
        h = hotel(events=[ev(1, "guest.arrived", booking_id="B1"), ev(2, "guest.arrived", booking_id="B2")])
        h.poll(); h.poll()
        self.assertEqual((h.cursor, len(h.seen), len(h.arrived)), ("E9", 2, 2))
    def test_dry_run_never_sends(self):
        def opener(*a, **k): raise AssertionError("sent")
        self.assertEqual(Api("k", False, None, opener).post("/clean", {})[0], 0)

if __name__ == "__main__":
    unittest.main()
