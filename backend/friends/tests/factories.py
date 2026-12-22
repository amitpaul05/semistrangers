import factory

from accounts.tests.factories import UserFactory
from friends.models import Friendship


class FriendshipFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Friendship

    requester = factory.SubFactory(UserFactory)
    addressee = factory.SubFactory(UserFactory)
    status = Friendship.Status.ACCEPTED
