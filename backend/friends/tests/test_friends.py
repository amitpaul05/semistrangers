from datetime import timedelta

import pytest
from django.conf import settings
from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from accounts.tests.factories import PASSWORD, UserFactory
from core.testing import ApiTestCase
from friends.models import ChatRequest, Friendship
from friends.services import ChatRequestService
from friends.throttles import FriendRequestThrottle

from .factories import FriendshipFactory

FRIENDS_URL = "/backend/api/friends/"


@pytest.mark.django_db(transaction=True)
class TestFriendRequests(ApiTestCase):
    def test_a_code_becomes_a_friendship_only_after_accepting(self, alex, mitu):
        User.objects.update(last_online=timezone.now())
        sloppy_code = alex.friend_code.replace("-", "").lower()

        request = self.client_for(mitu).post(FRIENDS_URL, {"friend_code": sloppy_code})
        url = f"{FRIENDS_URL}{request.data['id']}/accept/"

        assert request.status_code == 201
        assert request.data["status"] == "PENDING"
        assert self.client_for(mitu).post(url).status_code == 404

        (incoming,) = self.client_for(alex).get(FRIENDS_URL).data
        assert (incoming["direction"], incoming["display_name"]) == ("incoming", "Mitu")
        assert incoming["last_online"] is None
        assert request.data["last_online"] is None

        assert self.client_for(alex).post(url).data["status"] == "ACCEPTED"
        (friend,) = self.client_for(mitu).get(FRIENDS_URL).data
        assert friend["status"] == "ACCEPTED"
        assert friend["last_online"]

    def test_asking_each_other_makes_friends_at_once(self, alex, mitu):
        self.client_for(mitu).post(FRIENDS_URL, {"friend_code": alex.friend_code})
        response = self.client_for(alex).post(FRIENDS_URL, {"friend_code": mitu.friend_code})

        assert response.data["status"] == "ACCEPTED"
        assert Friendship.objects.count() == 1

    def test_pointless_requests_are_refused(self, alex, mitu):
        client = self.client_for(alex)
        client.post(FRIENDS_URL, {"friend_code": mitu.friend_code})

        for code in (alex.friend_code, mitu.friend_code, "ZZZ-ZZZ"):
            assert client.post(FRIENDS_URL, {"friend_code": code}).status_code == 400
        assert Friendship.objects.count() == 1

    def test_codes_cannot_be_guessed_in_bulk(self, alex, monkeypatch):
        monkeypatch.setitem(FriendRequestThrottle.THROTTLE_RATES, "friend_request", "1/hour")
        client = self.client_for(alex)

        assert client.post(FRIENDS_URL, {"friend_code": "ZZZ-ZZZ"}).status_code == 400
        assert client.post(FRIENDS_URL, {"friend_code": "ZZZ-ZZY"}).status_code == 429

    def test_friends_need_a_login(self, api, db):
        assert api.get(FRIENDS_URL).status_code == 403


@pytest.mark.django_db(transaction=True)
class TestManagingFriends(ApiTestCase):
    def test_a_nickname_is_visible_only_to_its_author(self, alex, mitu):
        friendship = FriendshipFactory(requester=alex, addressee=mitu)
        url = f"{FRIENDS_URL}{friendship.pk}/"

        response = self.client_for(mitu).patch(url, {"nickname": "Alex from Sylhet"})

        assert response.data["nickname"] == "Alex from Sylhet"
        assert "Sylhet" not in str(self.client_for(alex).get(FRIENDS_URL).data)
        assert "Sylhet" not in self.saved_value(friendship, "addressee_nickname")

    def test_unfriending_removes_both_sides(self, alex, mitu):
        friendship = FriendshipFactory(requester=alex, addressee=mitu)

        assert self.client_for(mitu).delete(f"{FRIENDS_URL}{friendship.pk}/").status_code == 204
        assert self.client_for(alex).get(FRIENDS_URL).data == []

    def test_blocking_is_silent_and_can_be_undone(self, alex, mitu):
        friendship = FriendshipFactory(requester=alex, addressee=mitu)
        block = self.client_for(mitu).post(f"{FRIENDS_URL}{friendship.pk}/block/")

        assert block.status_code == 201
        assert self.client_for(alex).get(FRIENDS_URL).data == []

        request = self.client_for(alex).post(FRIENDS_URL, {"friend_code": mitu.friend_code})
        assert request.status_code == 201
        assert self.client_for(alex).get(FRIENDS_URL).data[0]["status"] == "PENDING"
        assert self.client_for(mitu).get(FRIENDS_URL).data == []
        assert (
            self.client_for(mitu).post(f"{FRIENDS_URL}{request.data['id']}/accept/").status_code
            == 404
        )

        blocks_url = f"{FRIENDS_URL}blocks/"
        assert self.client_for(alex).delete(f"{blocks_url}{block.data['id']}/").status_code == 404
        assert self.client_for(mitu).delete(f"{blocks_url}{block.data['id']}/").status_code == 204
        assert len(self.client_for(mitu).get(FRIENDS_URL).data) == 1

    def test_a_chat_request_waits_until_it_is_dismissed_or_too_old(self, alex, mitu):
        friendship = FriendshipFactory(requester=alex, addressee=mitu)
        alex_api, mitu_api = self.client_for(alex), self.client_for(mitu)
        dismiss_url = f"{FRIENDS_URL}{friendship.pk}/dismiss-chat-request/"

        def seen_by(client):
            (friend,) = client.get(FRIENDS_URL).data
            return bool(friend["asked_at"]), bool(friend["asked_me_at"]), friend["asked_me_is_new"]

        assert ChatRequestService(alex).ask(friendship)
        assert seen_by(alex_api) == (True, False, False)
        assert seen_by(mitu_api) == (False, True, True)

        # Only the person who was asked can see or dismiss it.
        for client, still_new in ((alex_api, True), (mitu_api, False)):
            assert client.post(f"{FRIENDS_URL}chat-requests-seen/").status_code == 204
            assert seen_by(mitu_api) == (False, True, still_new)
        assert alex_api.post(dismiss_url).status_code == 204
        assert seen_by(mitu_api)[1] is True
        assert self.client_for(UserFactory()).post(dismiss_url).status_code == 404
        assert mitu_api.post(dismiss_url).status_code == 204
        assert seen_by(alex_api) == (False, False, False)

        ChatRequestService(mitu).ask(friendship)
        ChatRequestService(alex).ask(friendship)
        assert seen_by(alex_api) == (True, False, False)
        assert seen_by(mitu_api) == (False, True, True)
        long_ago = timezone.now() - timedelta(seconds=settings.CHAT_REQUEST_SECONDS + 60)
        ChatRequest.objects.update(asked_at=long_ago)
        assert seen_by(mitu_api) == (False, False, False)
        call_command("delete_old_guests")
        assert not ChatRequest.objects.exists()

    def test_strangers_cannot_touch_a_friendship(self, alex, mitu):
        friendship = FriendshipFactory(requester=alex, addressee=mitu)
        outsider = self.client_for(UserFactory())
        url = f"{FRIENDS_URL}{friendship.pk}/"

        assert outsider.delete(url).status_code == 404
        assert outsider.patch(url, {"nickname": "x"}).status_code == 404
        assert outsider.post(f"{url}block/").status_code == 404

    def test_staff_never_see_nicknames(self, client, alex, mitu):
        friendship = FriendshipFactory(
            requester=alex, addressee=mitu, requester_nickname="Secret name"
        )
        client.force_login(User.objects.create_superuser("root_admin", PASSWORD))

        page = client.get(f"/backend/admin/friends/friendship/{friendship.pk}/change/")

        assert page.status_code == 200
        assert "Secret name" not in page.content.decode()
