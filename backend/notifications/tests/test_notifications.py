import pytest

from core.testing import ApiTestCase
from friends.tests.factories import FriendshipFactory
from notifications.models import PushDevice


@pytest.mark.django_db(transaction=True)
class TestPushDevices(ApiTestCase):
    def test_friends_know_who_can_be_notified(self, api, alex, mitu):
        FriendshipFactory(requester=alex, addressee=mitu)
        alex_api, mitu_api = self.client_for(alex), self.client_for(mitu)

        def mitu_is_reachable():
            (friend,) = alex_api.get("/backend/api/friends/").data
            return friend["reachable"]

        assert api.get(self.PUSH_DEVICE_URL).status_code == 403
        assert len(mitu_api.get(self.PUSH_DEVICE_URL).data["public_key"]) == 87
        assert mitu_is_reachable() is False

        device = self.allow_notifications(mitu_api)
        self.allow_notifications(mitu_api)
        saved = PushDevice.objects.get()
        assert mitu_is_reachable() is True
        for field in ("endpoint", "p256dh", "auth"):
            assert device[field] not in self.saved_value(saved, field)

        for change in (
            {"endpoint": "https://evil.example/fcm.googleapis.com"},
            {"endpoint": "https://notpush.apple.com/x"},
            {"endpoint": "http://fcm.googleapis.com/x"},
            {"endpoint": "https://fcm.googleapis.com:6379/x"},
            {"endpoint": "https://me@fcm.googleapis.com/x"},
            {"p256dh": "A" * 87},
            {"auth": "short"},
        ):
            response = mitu_api.post(self.PUSH_DEVICE_URL, {**device, **change})
            assert (response.status_code, set(response.data)) == (400, set(change))

        # The same browser, after someone else logged in there.
        self.allow_notifications(alex_api)
        assert PushDevice.objects.get().user == alex
        assert mitu_is_reachable() is False

        assert alex_api.delete(self.PUSH_DEVICE_URL).status_code == 204
        assert not PushDevice.objects.exists()
