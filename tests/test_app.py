from copy import deepcopy
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class ActivityApiTests(unittest.TestCase):
    def setUp(self):
        self.activities = {
            "Chess Club": {
                "description": "Play chess",
                "schedule": "Fridays",
                "max_participants": 12,
                "participants": ["student@example.com", "other@example.com"],
            },
            "Art Club": {
                "description": "Make art",
                "schedule": "Mondays",
                "max_participants": 10,
                "participants": ["student@example.com"],
            },
        }
        self.activities_patch = patch.dict(activities, self.activities, clear=True)
        self.activities_patch.start()
        self.addCleanup(self.activities_patch.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_root_redirects_to_static_index(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/static/index.html")

    def test_get_activities_returns_activity_details(self):
        expected = deepcopy(self.activities)

        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)

    def test_signup_adds_participant_to_selected_activity(self):
        email = "new.student@example.com"

        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": email},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": f"Signed up {email} for Chess Club"})
        self.assertEqual(
            activities["Chess Club"]["participants"],
            ["student@example.com", "other@example.com", email],
        )
        self.assertEqual(activities["Art Club"]["participants"], ["student@example.com"])

    def test_signup_rejects_duplicate_without_changing_participants(self):
        original = deepcopy(self.activities)

        response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "student@example.com"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Student already signed up for this activity")
        self.assertEqual(activities, original)

    def test_signup_rejects_unknown_activity_without_changing_participants(self):
        original = deepcopy(self.activities)

        response = self.client.post(
            "/activities/Missing/signup",
            params={"email": "student@example.com"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")
        self.assertEqual(activities, original)

    def test_signup_requires_email_without_changing_participants(self):
        original = deepcopy(self.activities)

        response = self.client.post("/activities/Chess%20Club/signup")

        self.assertEqual(response.status_code, 422)
        self.assertEqual(activities, original)

    def test_unregister_removes_only_selected_participant_from_selected_activity(self):
        email = "student@example.com"

        response = self.client.delete(
            "/activities/Chess%20Club/unregister",
            params={"email": email},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": f"Unregistered {email} from Chess Club"})
        self.assertEqual(activities["Chess Club"]["participants"], ["other@example.com"])
        self.assertEqual(activities["Art Club"]["participants"], ["student@example.com"])

    def test_unregister_unknown_activity_or_participant(self):
        original = deepcopy(self.activities)

        for activity, email, detail in (
            ("Missing", "student@example.com", "Activity not found"),
            ("Chess Club", "missing@example.com", "Student not signed up for this activity"),
        ):
            with self.subTest(activity=activity):
                response = self.client.delete(
                    f"/activities/{activity}/unregister",
                    params={"email": email},
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json()["detail"], detail)

        self.assertEqual(activities, original)

    def test_unregister_requires_email(self):
        original = deepcopy(self.activities)

        response = self.client.delete("/activities/Chess%20Club/unregister")

        self.assertEqual(response.status_code, 422)
        self.assertEqual(activities, original)


if __name__ == "__main__":
    unittest.main()
