from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def activities(monkeypatch):
    data = {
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
    monkeypatch.setattr(app_module, "activities", data)
    return data


@pytest.fixture
def client(activities):
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_details(client, activities):
    expected = deepcopy(activities)

    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == expected


def test_signup_adds_participant_to_selected_activity(client, activities):
    email = "new.student@example.com"

    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Chess Club"}
    assert activities["Chess Club"]["participants"] == [
        "student@example.com", "other@example.com", email
    ]
    assert activities["Art Club"]["participants"] == ["student@example.com"]


def test_signup_rejects_duplicate_without_changing_participants(client, activities):
    original = deepcopy(activities)

    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activities == original


def test_signup_rejects_unknown_activity_without_changing_participants(client, activities):
    original = deepcopy(activities)

    response = client.post(
        "/activities/Missing/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
    assert activities == original


def test_signup_requires_email_without_changing_participants(client, activities):
    original = deepcopy(activities)

    response = client.post("/activities/Chess%20Club/signup")

    assert response.status_code == 422
    assert activities == original


def test_unregister_removes_only_selected_participant_from_selected_activity(client, activities):
    email = "student@example.com"

    response = client.delete(
        "/activities/Chess%20Club/unregister",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from Chess Club"}
    assert activities["Chess Club"]["participants"] == ["other@example.com"]
    assert activities["Art Club"]["participants"] == ["student@example.com"]


@pytest.mark.parametrize(
    ("activity", "email", "detail"),
    [
        ("Missing", "student@example.com", "Activity not found"),
        ("Chess Club", "missing@example.com", "Student not signed up for this activity"),
    ],
)
def test_unregister_unknown_activity_or_participant(client, activities, activity, email, detail):
    original = deepcopy(activities)

    response = client.delete(
        f"/activities/{activity}/unregister",
        params={"email": email},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == detail
    assert activities == original


def test_unregister_requires_email(client, activities):
    original = deepcopy(activities)

    response = client.delete("/activities/Chess%20Club/unregister")

    assert response.status_code == 422
    assert activities == original
