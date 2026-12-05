import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.test import override_settings

from accounts.models import User
from roster.consumers import NotificationConsumer


@pytest.mark.parametrize("role", [User.Role.COORDINATOR, User.Role.STAFF])
@pytest.mark.django_db
@override_settings(
    CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
)
def test_authenticated_project_roles_can_connect_to_notifications(role):
    async def connect():
        communicator = WebsocketCommunicator(
            NotificationConsumer.as_asgi(), "/ws/notifications/"
        )
        communicator.scope["user"] = User(username="test", role=role)

        connected, _ = await communicator.connect()
        assert connected
        await communicator.disconnect()

    async_to_sync(connect)()


def test_anonymous_websocket_connection_is_rejected():
    async def connect():
        communicator = WebsocketCommunicator(
            NotificationConsumer.as_asgi(), "/ws/notifications/"
        )
        communicator.scope["user"] = AnonymousUser()

        connected, close_code = await communicator.connect()

        assert not connected
        assert close_code == 4401

    async_to_sync(connect)()


def test_authenticated_user_without_project_role_is_rejected():
    async def connect():
        communicator = WebsocketCommunicator(
            NotificationConsumer.as_asgi(), "/ws/notifications/"
        )
        communicator.scope["user"] = User(username="test", role="")

        connected, close_code = await communicator.connect()

        assert not connected
        assert close_code == 4401

    async_to_sync(connect)()
