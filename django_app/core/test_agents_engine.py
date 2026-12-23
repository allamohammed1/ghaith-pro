from datetime import date, timedelta
from unittest import TestCase
from . import agents_engine as e

TODAY = date(2026, 12, 22)

def req(i, quantity=2, contact="x"):
    return {"id": i, "region": "r", "category": "food", "quantity": quantity, "description": "d",
            "contact": contact, "created": TODAY - timedelta(days=3)}

class Engine(TestCase):
    def test_region_balance_advises_without_proposing(self):
        found, props = e.region_balance({("a", "food"): 5}, {("b", "food"): 8}, {"b"})
        self.assertEqual(props, [])
        self.assertEqual(len(found), 3)

    def test_permissions_are_an_intersection(self):
        self.assertEqual(e.allowed(["review_queue", "guide", "nope"], "beneficiary"), ["guide"])

    def test_queue_never_promises_the_same_stock_twice(self):
        _, props = e.review_queue([req(1), req(2)], {("r", "food"): 3}, TODAY, True)
        self.assertEqual([p["target"] for p in props], [1])

    def test_incomplete_request_is_flagged_not_proposed_or_rejected(self):
        found, props = e.review_queue([req(1, contact="")], {("r", "food"): 9}, TODAY, True)
        self.assertEqual(props, [])
        self.assertEqual(found[0]["level"], "warn")

    def test_admin_gets_no_proposals(self):
        self.assertEqual(e.review_queue([req(1)], {("r", "food"): 9}, TODAY, False)[1], [])

    def test_stock_expiry(self):
        rows = [{"id": i, "available": 1, "expires": TODAY + timedelta(days=d)} for i, d in enumerate((-1, 0, 30))]
        self.assertEqual([f["level"] for f in e.stock_check(rows, TODAY)[0]], ["bad", "warn"])

    def test_only_expired_reservation_is_proposed_for_release(self):
        rows = [{"id": 1, "status": "reserved", "region": "r", "expires": TODAY - timedelta(days=1)},
                {"id": 2, "status": "reserved", "region": "r", "expires": None}]
        self.assertEqual([p["target"] for p in e.delivery_watch(rows, TODAY, True)[1]], [1])
