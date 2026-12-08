import pytest
from django.urls import reverse

from accounts.models import User


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "selected_role", "expected_url"),
    [
        (User.Role.COORDINATOR, "COORDINATOR", "/coordinator/"),
        (User.Role.STAFF, "STAFF", "/"),
    ],
)
def test_login_accepts_matching_role(client, role, selected_role, expected_url):
    User.objects.create_user(
        username="test-user",
        password="Pass@12345",
        role=role,
    )

    response = client.post(
        reverse("login"),
        {
            "username": "test-user",
            "password": "Pass@12345",
            "login_role": selected_role,
            "institute": "karachi_campus",
        },
    )

    assert response.status_code == 302
    assert response.url == expected_url
    assert client.session["_auth_user_id"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("actual_role", "selected_role"),
    [
        (User.Role.COORDINATOR, "STAFF"),
        (User.Role.STAFF, "COORDINATOR"),
    ],
)
def test_login_rejects_mismatched_role(client, actual_role, selected_role):
    User.objects.create_user(
        username="test-user",
        password="Pass@12345",
        role=actual_role,
    )

    response = client.post(
        reverse("login"),
        {
            "username": "test-user",
            "password": "Pass@12345",
            "login_role": selected_role,
            "institute": "karachi_campus",
        },
    )

    assert response.status_code == 200
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_alternate_login_url_uses_role_validation(client):
    User.objects.create_user(
        username="staff-user",
        password="Pass@12345",
        role=User.Role.STAFF,
    )

    response = client.post(
        "/login/",
        {
            "username": "staff-user",
            "password": "Pass@12345",
            "login_role": "COORDINATOR",
            "institute": "karachi_campus",
        },
    )

    assert response.status_code == 200
    assert "_auth_user_id" not in client.session
