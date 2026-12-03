# Hampton Garage - seller review tests (database calls are mocked)
# AI assistance: Claude (Anthropic) helped draft these tests.
# Ezaria Alexander reviewed every test, ran them, and edited them to match the app.
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, BACKEND_ROOT):
    if path not in sys.path:
        sys.path.append(path)

CTRL = "controllers.review_controller"
STORE = {"id": 5, "owner_id": 99}
EMPTY = {"average": 0, "count": 0, "reviews": []}

class TestReviews(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with patch("app.create_vault_tables"):
            from app import create_app
            cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.app.test_client()

    def login(self, user_id=42):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user_id
            sess["role"] = "user"

    def post(self, body):
        return self.client.post("/api/storefronts/5/reviews", json=body)

    @patch(f"{CTRL}.get_storefront_by_id", return_value=None)
    def test_list_unknown_storefront_is_404(self, _):
        self.assertEqual(self.client.get("/api/storefronts/5/reviews").status_code, 404)

    @patch(f"{CTRL}.get_reviews", return_value=EMPTY)
    @patch(f"{CTRL}.get_storefront_by_id", return_value=STORE)
    def test_list_is_public_and_cannot_review_when_logged_out(self, *_):
        res = self.client.get("/api/storefronts/5/reviews")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.get_json()["can_review"])

    def test_post_requires_login(self):
        self.assertEqual(self.post({"rating": 5}).status_code, 401)

    @patch(f"{CTRL}.add_review")
    def test_post_rejects_bad_rating(self, add):
        self.login()
        for bad in (0, 6, "5", None, True):
            self.assertEqual(self.post({"rating": bad}).status_code, 400)
        add.assert_not_called()

    @patch(f"{CTRL}.add_review")
    def test_post_rejects_long_comment(self, add):
        self.login()
        self.assertEqual(self.post({"rating": 5, "comment": "x" * 501}).status_code, 400)
        add.assert_not_called()

    @patch(f"{CTRL}.add_review")
    @patch(f"{CTRL}.find_reviewable_order", return_value=7)
    @patch(f"{CTRL}.get_storefront_by_id", return_value=STORE)
    def test_owner_cannot_review_own_store(self, _s, find, add):
        self.login(user_id=99)
        self.assertEqual(self.post({"rating": 5}).status_code, 403)
        add.assert_not_called()

    @patch(f"{CTRL}.add_review")
    @patch(f"{CTRL}.find_reviewable_order", return_value=None)
    @patch(f"{CTRL}.get_storefront_by_id", return_value=STORE)
    def test_buyer_without_paid_order_cannot_review(self, _s, _f, add):
        self.login()
        self.assertEqual(self.post({"rating": 5}).status_code, 403)
        add.assert_not_called()

    @patch(f"{CTRL}.add_review", return_value=11)
    @patch(f"{CTRL}.find_reviewable_order", return_value=7)
    @patch(f"{CTRL}.get_storefront_by_id", return_value=STORE)
    def test_buyer_with_paid_order_can_review(self, _s, _f, add):
        self.login()
        res = self.post({"rating": 4, "comment": "  Fast meetup  "})
        self.assertEqual(res.status_code, 201)
        add.assert_called_once_with(5, 42, 7, 4, "Fast meetup")

    @patch(f"{CTRL}.add_review", side_effect=RuntimeError("db down"))
    @patch(f"{CTRL}.find_reviewable_order", return_value=7)
    @patch(f"{CTRL}.get_storefront_by_id", return_value=STORE)
    def test_database_failure_returns_500(self, *_):
        self.login()
        self.assertEqual(self.post({"rating": 5}).status_code, 500)


if __name__ == "__main__":
    unittest.main()