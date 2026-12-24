import os
import subprocess
import sys

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from accounts.models import User
from accounts.throttles import LoginUsernameThrottle
from core.testing import ApiTestCase

from .factories import PASSWORD, UserFactory

ACCOUNTS_URL = "/backend/api/accounts/"
SIGNUP = {"username": "Alex_CTG", "display_name": "Alex", "password": PASSWORD}


@pytest.mark.django_db(transaction=True)
class TestSignUpAndLogin(ApiTestCase):
    def test_an_account_survives_a_new_incognito_window(self, api):
        response = api.post(f"{ACCOUNTS_URL}signup/", SIGNUP)

        assert response.status_code == 201
        assert set(response.data["user"]) == {"username", "display_name", "friend_code"}
        assert response.data["user"]["username"] == "alex_ctg"
        assert api.get(f"{ACCOUNTS_URL}session/").data["user"]["display_name"] == "Alex"

        fresh_window = APIClient()
        assert fresh_window.get(f"{ACCOUNTS_URL}session/").data["user"] is None
        login = fresh_window.post(
            f"{ACCOUNTS_URL}login/", {"username": "ALEX_ctg", "password": PASSWORD}
        )

        assert login.status_code == 200
        assert login.data["user"]["friend_code"] == response.data["user"]["friend_code"]

        assert fresh_window.post(f"{ACCOUNTS_URL}logout/").status_code == 204
        assert fresh_window.get(f"{ACCOUNTS_URL}session/").data["user"] is None

    def test_display_names_repeat_but_usernames_do_not(self, api):
        api.post(f"{ACCOUNTS_URL}signup/", SIGNUP)

        same_username = APIClient().post(f"{ACCOUNTS_URL}signup/", SIGNUP)
        same_name = APIClient().post(
            f"{ACCOUNTS_URL}signup/", {**SIGNUP, "username": "nightalex"}
        )

        assert same_username.status_code == 400
        assert same_name.status_code == 201

    @pytest.mark.parametrize(
        "change",
        [
            {"username": "a b"},
            {"username": "ab"},
            {"username": "a" * 31},
            {"password": "123"},
            {"password": "5820471936"},
            {"password": "alex_ctg"},
            {"display_name": "  "},
            {"username": "", "display_name": "", "password": ""},
        ],
    )
    def test_bad_details_are_rejected(self, api, change):
        response = api.post(f"{ACCOUNTS_URL}signup/", {**SIGNUP, **change})

        assert response.status_code == 400
        assert set(response.data) == set(change)
        assert set(api.post(f"{ACCOUNTS_URL}login/", {}).data) == {"username", "password"}

    def test_login_errors_do_not_reveal_which_usernames_exist(self, api):
        user = UserFactory()

        known = api.post(
            f"{ACCOUNTS_URL}login/", {"username": user.username, "password": "wrong"}
        )
        unknown = api.post(
            f"{ACCOUNTS_URL}login/", {"username": "nobody", "password": "wrong"}
        )

        assert known.status_code == unknown.status_code == 400
        assert known.data == unknown.data

    def test_login_is_limited_per_username_across_addresses(self, api, monkeypatch):
        monkeypatch.setitem(LoginUsernameThrottle.THROTTLE_RATES, "login_username", "2/hour")
        user = UserFactory()

        statuses = [
            api.post(
                f"{ACCOUNTS_URL}login/",
                {"username": user.username, "password": "wrong"},
                headers={"X-Forwarded-For": f"10.0.0.{attempt}"},
            ).status_code
            for attempt in range(3)
        ]

        assert statuses == [400, 400, 429]

    def test_anonymous_posts_need_a_csrf_token(self):
        response = APIClient(enforce_csrf_checks=True).post(f"{ACCOUNTS_URL}signup/", SIGNUP)

        assert response.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestRecovery(ApiTestCase):
    def test_recovery_resets_the_password_and_logs_out_other_devices(self, api):
        signup = api.post(f"{ACCOUNTS_URL}signup/", SIGNUP).data
        recovery = {
            "username": "alex_ctg",
            "recovery_code": signup["recovery_code"].lower().replace("-", " "),
            "new_password": "window-light-7",
        }

        new_device = APIClient()
        response = new_device.post(f"{ACCOUNTS_URL}recover/", recovery)

        assert response.status_code == 200
        assert response.data["recovery_code"] != signup["recovery_code"]
        assert new_device.get(f"{ACCOUNTS_URL}session/").data["user"]
        assert api.get(f"{ACCOUNTS_URL}session/").data["user"] is None
        assert APIClient().post(f"{ACCOUNTS_URL}recover/", recovery).status_code == 400

    def test_the_code_is_never_stored_readable(self, api):
        code = api.post(f"{ACCOUNTS_URL}signup/", SIGNUP).data["recovery_code"]

        assert code not in User.objects.get().recovery_code_hash

    def test_unknown_username_looks_like_a_wrong_code(self, api):
        user = UserFactory()
        payload = {"recovery_code": "AAAA-BBBB-CCCC", "new_password": "window-light-7"}

        known = api.post(f"{ACCOUNTS_URL}recover/", {**payload, "username": user.username})
        unknown = api.post(f"{ACCOUNTS_URL}recover/", {**payload, "username": "nobody"})

        assert known.status_code == unknown.status_code == 400
        assert known.data == unknown.data


@pytest.mark.django_db(transaction=True)
class TestAdmin(ApiTestCase):
    def test_staff_can_add_a_user_and_reset_a_password(self, client):
        client.force_login(User.objects.create_superuser("root_admin", PASSWORD))
        form = {
            "username": "mitu_dhk",
            "display_name": "Mitu",
            "usable_password": "true",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }

        assert client.post("/backend/admin/accounts/user/add/", form).status_code == 302
        user = User.objects.get(username="mitu_dhk")
        reset = {"usable_password": "true", "password1": "new-lamp-88", "password2": "new-lamp-88"}
        url = f"/backend/admin/accounts/user/{user.pk}/password/"

        assert client.post(url, reset).status_code == 302
        user.refresh_from_db()
        assert user.check_password("new-lamp-88")


@pytest.mark.django_db
class TestMigrations:
    def test_models_have_no_missing_migrations(self):
        call_command("makemigrations", "--check", "--dry-run")


class TestSecretKey:
    @pytest.mark.parametrize(
        ("secret_key", "starts"),
        [("", False), ("django-insecure-change-me-in-production", False), ("private", True)],
    )
    def test_production_needs_a_private_key(self, secret_key, starts):
        result = subprocess.run(
            [sys.executable, "-c", "import core.settings"],
            env={**os.environ, "DEBUG": "False", "SECRET_KEY": secret_key},
            capture_output=True,
            text=True,
        )

        assert (result.returncode == 0) is starts
        assert starts or "Set a private SECRET_KEY" in result.stderr
