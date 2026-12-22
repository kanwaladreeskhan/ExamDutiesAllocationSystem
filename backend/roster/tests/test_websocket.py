import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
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


@pytest.mark.django_db
@override_settings(
    CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
)
def test_connected_staff_receives_replacement_notification():
    async def connect_and_receive():
        communicator = WebsocketCommunicator(
            NotificationConsumer.as_asgi(), "/ws/notifications/"
        )
        communicator.scope["user"] = User(username="staff", role=User.Role.STAFF)

        connected, _ = await communicator.connect()
        assert connected
        await get_channel_layer().group_send(
            "notifications",
            {
                "type": "duty_update",
                "message": "A replacement was made to your exam duty.",
            },
        )

        message = await communicator.receive_json_from()
        assert message == {
            "type": "duty_update",
            "title": "Roster Updated",
            "message": "A replacement was made to your exam duty.",
            "version": None,
        }
        await communicator.disconnect()

    async_to_sync(connect_and_receive)()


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