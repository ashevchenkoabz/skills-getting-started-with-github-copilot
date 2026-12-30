import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.activities = {
            "Chess Club": {"participants": ["student@example.com", "other@example.com"]},
            "Art Club": {"participants": ["student@example.com"]},
        }
        self.activities_patch = patch.dict(activities, self.activities, clear=True)
        self.activities_patch.start()
        self.addCleanup(self.activities_patch.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_unregister_removes_only_selected_participant_from_selected_activity(self):
        response = self.client.delete(
            "/activities/Chess%20Club/unregister",
            params={"email": "student@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(activities["Chess Club"]["participants"], ["other@example.com"])
        self.assertEqual(activities["Art Club"]["participants"], ["student@example.com"])

    def test_unregister_unknown_activity_or_participant(self):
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

        self.assertEqual(
            activities["Chess Club"]["participants"],
            ["student@example.com", "other@example.com"],
        )

    def test_unregister_requires_email(self):
        response = self.client.delete("/activities/Chess%20Club/unregister")

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
