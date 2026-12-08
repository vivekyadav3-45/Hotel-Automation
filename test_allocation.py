import unittest
from test_hotel import hotel, grid, book, ev

def only(h, *free):
    h.rooms = grid()
    for n, r in h.rooms.items():
        if n not in free:
            r["occupied_by"] = "X"

class Allocation(unittest.TestCase):
    def test_waiting_guest_takes_future_reservation(self):
        h = hotel(); only(h, "201"); h.now = 600
        h.report = {"B1": book(), "B2": {**book(), "booking_id": "B2", "guest": "B", "room": "201", "arrival_time": "15:00"}}
        h.arrived = {"B1": 600}; h.allocate()
        self.assertEqual(h.api.posts[0][1], {"booking_id": "B1", "room": "201"})
    def test_missed_guest_releases_room(self):
        h = hotel(); only(h); h.now = 700
        h.report = {"B1": book(room="201")}; h.arrived = {"B1": 600}; h.allocate()
        self.assertNotIn("201", h.held("B2"))
    def test_good_preassigned_room_is_not_missed(self):
        h = hotel(); h.now = 700
        h.report = {"B1": book(room="201")}; h.arrived = {"B1": 600}; h.allocate()
        self.assertEqual((h.api.posts, h.gone, h.arrived), ([], set(), {}))
    def test_refused_room_tries_another(self):
        h = hotel(result=(409, {"error": "no"})); h.report = {"B1": book()}; h.arrived = {"B1": 360}
        h.allocate(); h.allocate()
        self.assertNotEqual(h.api.posts[0][1]["room"], h.api.posts[1][1]["room"])
    def test_dirty_and_occupied_never_used(self):
        h = hotel(); only(h, "201"); h.rooms["201"]["clean"] = False
        h.report = {"B1": book()}; h.arrived = {"B1": 360}; h.allocate()
        self.assertEqual(h.api.posts, [])
    def test_booking_change_upgrades_size(self):
        h = hotel(); h.report = {"B1": book(room="201")}; h.arrived = {"B1": 360}
        h.handle(ev(1, "booking.changed", booking_id="B1", changes={"room_type": "family"}))
        h.allocate()
        self.assertTrue(h.api.posts[0][1]["room"].endswith("5"))
    def test_restart_replay_keeps_housed_guest(self):
        h = hotel(); h.now = 900; h.rooms = grid(r201={"occupied_by": "B1"})
        h.report = {"B1": book(room="201")}; h.arrived = {"B1": 600}; h.allocate()
        self.assertEqual((h.api.posts, h.gone), ([], set()))
    def test_noise_and_lost_property(self):
        from messages import analyse
        self.assertIn("noise", analyse("Loud music next door")[0])
        self.assertIn("lost_property", analyse("I left my charger")[0])

if __name__ == "__main__":
    unittest.main()
