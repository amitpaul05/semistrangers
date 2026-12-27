import os
import subprocess
import sys
from datetime import timedelta
from io import StringIO

import pytest
from django.conf import settings
from django.contrib.admin.models import ADDITION, LogEntry
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.auth.hashers import make_password
from django.contrib.sessions.backends.db import SessionStore as DatabaseSessionStore
from django.contrib.sessions.models import Session
from django.core.management import CommandError, call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.management.commands import rotate_secret_key
from accounts.models import User
from accounts.services import SessionService
from accounts.throttles import LoginUsernameThrottle
from core.testing import ApiTestCase
from friends.tests.factories import FriendshipFactory
from notifications.models import PushDevice

from .factories import PASSWORD, UserFactory

ACCOUNTS_URL = "/backend/api/accounts/"
SIGNUP = {"username": "Alex_CTG", "display_name": "Alex", "password": PASSWORD}


@pytest.mark.django_db(transaction=True)
class TestSignUpAndLogin(ApiTestCase):
    def test_an_account_survives_a_new_incognito_window(self, api):
        response = api.post(f"{ACCOUNTS_URL}signup/", SIGNUP)

        assert response.status_code == 201
        assert set(response.data["user"]) == {
            "username", "display_name", "friend_code", "is_guest"
        }
        assert response.data["user"]["is_guest"] is False
        assert response.data["user"]["username"] == "alex_ctg"
        assert api.get(f"{ACCOUNTS_URL}session/").data["user"]["display_name"] == "Alex"
        user = User.objects.get()
        assert "alex_ctg" not in self.saved_value(user, "username")
        for person in (user, User(username="alex_ctg", display_name="Alex")):
            assert not {"alex_ctg", "Alex"} & {str(value) for value in vars(person).values()}
            assert person.username.decrypt() == "alex_ctg"
            assert person.display_name.decrypt() == "Alex"
        with pytest.raises(CommandError):
            call_command("dumpdata", "accounts.user", stdout=StringIO())

        fresh_window = APIClient()
        assert fresh_window.get(f"{ACCOUNTS_URL}session/").data["user"] is None
        login = fresh_window.post(
            f"{ACCOUNTS_URL}login/", {"username": "ALEX_ctg", "password": PASSWORD}
        )

        assert login.status_code == 200
        friend_code = login.data["user"]["friend_code"]
        assert friend_code == response.data["user"]["friend_code"]

        saved_keys = set(Session.objects.values_list("session_key", flat=True))
        assert len(saved_keys) == 2
        assert fresh_window.cookies[settings.SESSION_COOKIE_NAME].value not in saved_keys
        for saved_key in saved_keys:
            thief = APIClient()
            thief.cookies[settings.SESSION_COOKIE_NAME] = saved_key
            assert thief.get(f"{ACCOUNTS_URL}session/").data["user"] is None

        self.allow_notifications(api, "phone")
        self.allow_notifications(fresh_window, "laptop")
        assert fresh_window.post(f"{ACCOUNTS_URL}logout/").status_code == 204
        assert PushDevice.objects.get().endpoint.decrypt().endswith("/phone")
        assert fresh_window.get(f"{ACCOUNTS_URL}session/").data["user"] is None
        assert Session.objects.count() == 1

        guest_api = APIClient()
        for code, name, wrong in (
            ("ZZZ-ZZZ", "Mitu", "friend_code"),
            (friend_code, " ", "display_name"),
        ):
            details = {"friend_code": code, "display_name": name}
            refused = guest_api.post(f"{ACCOUNTS_URL}guest/", details)
            assert (refused.status_code, set(refused.data)) == (400, {wrong})
        assert User.objects.count() == 1

        guest = guest_api.post(
            f"{ACCOUNTS_URL}guest/", {"friend_code": friend_code, "display_name": "Mitu"}
        )
        assert (guest.status_code, guest.data["recovery_code"]) == (201, None)
        assert guest.data["user"]["is_guest"] is True
        assert guest_api.get(f"{ACCOUNTS_URL}session/").data["user"] == guest.data["user"]
        (request,) = api.get("/backend/api/friends/").data
        assert (request["display_name"], request["status"]) == ("Mitu", "PENDING")
        assert not User.objects.get(is_guest=True).has_usable_password()

    def test_a_guest_can_save_their_account(self, api, alex, monkeypatch):
        details = {"friend_code": alex.friend_code, "display_name": "Mitu"}
        assert api.post(f"{ACCOUNTS_URL}guest/", details).status_code == 201
        assert api.post(f"{ACCOUNTS_URL}logout/").status_code == 204
        assert not User.objects.filter(is_guest=True).exists()
        guest = api.post(f"{ACCOUNTS_URL}guest/", details).data["user"]
        session_key = api.cookies[settings.SESSION_COOKIE_NAME].value
        self.allow_notifications(api)
        saved = {"username": "Mitu_DHK", "display_name": "Mitu", "password": PASSWORD}

        assert APIClient().post(f"{ACCOUNTS_URL}save/", saved).status_code == 403
        for change in ({"password": "mitu_dhk"}, {"username": alex.username.decrypt()}):
            refused = api.post(f"{ACCOUNTS_URL}save/", {**saved, **change})
            assert (refused.status_code, set(refused.data)) == (400, set(change))

        response = api.post(f"{ACCOUNTS_URL}save/", saved)

        assert response.status_code == 200
        assert response.data["recovery_code"]
        assert response.data["user"] == {**guest, "username": "mitu_dhk", "is_guest": False}
        assert api.get(f"{ACCOUNTS_URL}session/").data["user"] == response.data["user"]
        assert len(api.get("/backend/api/friends/").data) == 1
        assert api.post(f"{ACCOUNTS_URL}save/", {**saved, "username": "again"}).status_code == 400

        # The same session as before, so its sockets and its device still belong to it.
        assert api.cookies[settings.SESSION_COOKIE_NAME].value == session_key
        assert PushDevice.objects.count() == 1
        assert APIClient().post(f"{ACCOUNTS_URL}login/", saved).status_code == 200
        # Every day someone visits, the login starts to count again.
        assert not api.get(f"{ACCOUNTS_URL}session/").cookies.get(settings.SESSION_COOKIE_NAME)
        monkeypatch.setattr(SessionService, "RENEW_EVERY_SECONDS", 0)
        renewed = api.get(f"{ACCOUNTS_URL}session/").cookies[settings.SESSION_COOKIE_NAME]
        assert (renewed.value, renewed["max-age"]) == (session_key, settings.SESSION_COOKIE_AGE)

        assert api.post(f"{ACCOUNTS_URL}logout/").status_code == 204
        assert not PushDevice.objects.exists()
        assert User.objects.filter(friend_code=guest["friend_code"]).exists()

    def test_only_old_guests_are_deleted(self, alex):
        long_ago = timezone.now() - timedelta(seconds=settings.SESSION_COOKIE_AGE + 60)
        old, returned, new = (User.objects.create_guest("Guest") for _ in range(3))
        User.objects.exclude(pk=new.pk).update(date_joined=long_ago)
        User.objects.filter(pk=returned.pk).update(last_online=timezone.now())
        output = StringIO()

        call_command("delete_old_guests", stdout=output)

        assert "Deleted guests: 1" in output.getvalue()
        assert set(User.objects.all()) == {alex, returned, new}

    def test_display_names_repeat_but_usernames_do_not(self, api):
        api.post(f"{ACCOUNTS_URL}signup/", SIGNUP)

        same_username = APIClient().post(f"{ACCOUNTS_URL}signup/", SIGNUP)
        same_name = APIClient().post(
            f"{ACCOUNTS_URL}signup/", {**SIGNUP, "username": "nightalex"}
        )

        assert same_username.status_code == 400
        assert same_name.status_code == 201
        saved_names = {self.saved_value(user, "display_name") for user in User.objects.all()}
        assert len(saved_names) == 2
        assert "Alex" not in saved_names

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
            f"{ACCOUNTS_URL}login/", {"username": user.username.decrypt(), "password": "wrong"}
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
                {"username": user.username.decrypt(), "password": "wrong"},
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

        self.allow_notifications(api)

        new_device = APIClient()
        response = new_device.post(f"{ACCOUNTS_URL}recover/", recovery)

        assert response.status_code == 200
        assert response.data["recovery_code"] != signup["recovery_code"]
        assert not PushDevice.objects.exists()
        assert new_device.get(f"{ACCOUNTS_URL}session/").data["user"]
        assert api.get(f"{ACCOUNTS_URL}session/").data["user"] is None
        assert APIClient().post(f"{ACCOUNTS_URL}recover/", recovery).status_code == 400

    def test_the_code_is_never_stored_readable(self, api):
        code = api.post(f"{ACCOUNTS_URL}signup/", SIGNUP).data["recovery_code"]

        assert code not in User.objects.get().recovery_code_hash

    def test_unknown_username_looks_like_a_wrong_code(self, api):
        user = UserFactory()
        payload = {"recovery_code": "AAAA-BBBB-CCCC", "new_password": "window-light-7"}

        known = api.post(
            f"{ACCOUNTS_URL}recover/", {**payload, "username": user.username.decrypt()}
        )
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

        add_url = "/backend/admin/accounts/user/add/"
        assert client.post(add_url, form).status_code == 302
        assert client.post(add_url, form).status_code == 200
        assert User.objects.filter(username="mitu_dhk").count() == 1
        assert not LogEntry.objects.filter(object_repr__contains="mitu").exists()

        for search, found in (("mitu_dhk", 1), ("mitu_d", 0)):
            page = client.get("/backend/admin/accounts/user/", {"q": search})
            assert page.context["cl"].result_count == found

        user = User.objects.get(username="mitu_dhk")
        reset = {"usable_password": "true", "password1": "new-lamp-88", "password2": "new-lamp-88"}
        users_url = "/backend/admin/accounts/user/"
        change_url = f"{users_url}{user.pk}/change/"
        url = f"{users_url}{user.pk}/password/"

        assert client.get(users_url, {"is_guest__exact": 1}).context["cl"].result_count == 0
        for page_url in (users_url, change_url, url, f"{users_url}{user.pk}/history/"):
            page = client.get(page_url).content.decode()
            assert not [name for name in ("mitu_dhk", "Mitu", "root_admin") if name in page]
            if page_url in (users_url, change_url):
                assert self.saved_value(user, "username") in page
                assert self.saved_value(user, "display_name") in page

        change = {"is_active": "on", "username": "changed", "display_name": "Changed"}
        assert client.post(change_url, change).status_code == 302
        too_similar = {**reset, "password1": "mitu_dhk1", "password2": "mitu_dhk1"}
        assert client.post(url, too_similar).status_code == 200
        assert client.post(url, reset).status_code == 302
        user.refresh_from_db()
        assert user.check_password("new-lamp-88")
        assert (user.username.decrypt(), user.display_name.decrypt()) == ("mitu_dhk", "Mitu")


@pytest.mark.django_db
class TestMigrations:
    def test_models_have_no_missing_migrations(self):
        call_command("makemigrations", "--check", "--dry-run")


@pytest.mark.django_db(transaction=True)
class TestExistingData(ApiTestCase):
    BEFORE = [
        ("accounts", "0001_initial"),
        ("friends", "0001_initial"),
        ("admin", "0003_logentry_add_action_flag_choices"),
    ]

    @pytest.fixture
    def old_apps(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        executor.migrate(self.BEFORE)
        yield executor.loader.project_state(self.BEFORE).apps
        MigrationExecutor(connection).migrate(latest)

    @staticmethod
    def migrate_to_latest():
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_people_who_joined_earlier_notice_nothing(self, old_apps, api):
        password = make_password(PASSWORD)
        alex = old_apps.get_model("accounts", "User").objects.create(
            username="alex_ctg", display_name="Alex", password=password
        )
        mitu = old_apps.get_model("accounts", "User").objects.create(
            username="mitu_dhk", display_name="Mitu", friend_code="AAA-AAA"
        )
        old_apps.get_model("friends", "Friendship").objects.create(
            requester=alex, addressee=mitu, status="ACCEPTED", requester_nickname="Mitu from Dhaka"
        )
        content_type, _ = old_apps.get_model("contenttypes", "ContentType").objects.get_or_create(
            app_label="accounts", model="user"
        )
        old_apps.get_model("admin", "LogEntry").objects.create(
            user=alex,
            content_type=content_type,
            object_id=alex.pk,
            object_repr="alex_ctg",
            action_flag=ADDITION,
        )
        old_session = DatabaseSessionStore()
        old_session[SESSION_KEY] = str(alex.pk)
        old_session[BACKEND_SESSION_KEY] = SessionService.BACKEND
        old_session[HASH_SESSION_KEY] = User(password=password).get_session_auth_hash()
        old_session.save()

        self.migrate_to_latest()

        api.cookies[settings.SESSION_COOKIE_NAME] = old_session.session_key
        user = api.get(f"{ACCOUNTS_URL}session/").data["user"]
        assert (user["username"], user["display_name"]) == ("alex_ctg", "Alex")
        (friend,) = api.get("/backend/api/friends/").data
        assert (friend["display_name"], friend["nickname"]) == ("Mitu", "Mitu from Dhaka")
        login = {"username": "alex_ctg", "password": PASSWORD}
        assert APIClient().post(f"{ACCOUNTS_URL}login/", login).status_code == 200
        assert LogEntry.objects.get().object_repr == f"user {alex.pk}"


class TestSecretKey(ApiTestCase):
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

    @pytest.mark.django_db(transaction=True)
    def test_personal_data_moves_to_a_new_key(self, settings, monkeypatch, alex, mitu):
        FriendshipFactory(requester=alex, addressee=mitu, requester_nickname="Mitu from Dhaka")
        old_key, settings.SECRET_KEY = settings.SECRET_KEY, "a-new-private-key"

        def rotate(typed_key):
            monkeypatch.setattr(f"{rotate_secret_key.__name__}.getpass", lambda _: typed_key)
            output = StringIO()
            call_command("rotate_secret_key", stdout=output)
            return [int(line.split(": ")[1]) for line in output.getvalue().splitlines()[:3]]

        assert rotate("not-the-old-key") == [0, 0, 5]
        assert rotate(old_key) == [5, 0, 0]
        assert rotate(old_key) == [0, 5, 0]

        api = APIClient()
        alex.refresh_from_db()
        login = {"username": alex.username.decrypt(), "password": PASSWORD}
        assert api.post(f"{ACCOUNTS_URL}login/", login).status_code == 200
        (friend,) = api.get("/backend/api/friends/").data
        assert (friend["display_name"], friend["nickname"]) == ("Mitu", "Mitu from Dhaka")
