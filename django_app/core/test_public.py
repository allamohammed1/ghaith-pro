from .test_events import Base
from .models import HelpOffer

class PublicHelpTests(Base):
    offer = {"region": "r", "category": "food", "name": "n", "contact": "c"}

    def test_public_list_has_no_personal_data(self):
        res = self.client.get("/api/v1/public/needs")
        self.assertEqual(res.json(), [{"region": "r", "category": "food", "requests": 1, "units": 2, "centre": None}])
        for secret in ("secret-phone", "ben"):
            self.assertNotIn(secret, res.content.decode())

    def test_offers_reach_only_the_region_reviewer(self):
        self.assertEqual(self.client.post("/api/v1/public/offer", self.offer, format="json").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/offers").status_code, 401)
        for user, n in ((self.reviewer, 1), (self.outsider, 0)):
            self.client.force_authenticate(user)
            self.assertEqual(len(self.client.get("/api/v1/offers").json()), n)
        self.client.force_authenticate(self.person)
        self.assertEqual(self.client.get("/api/v1/offers").status_code, 403)

    def test_offers_are_limited(self):
        codes = [self.client.post("/api/v1/public/offer", self.offer, format="json").status_code for _ in range(7)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(HelpOffer.objects.count(), 5)
