import json
from channels.generic.websocket import AsyncWebsocketConsumer


class NotificationConsumer(AsyncWebsocketConsumer):
    # Called when WebSocket client connects
    async def connect(self):
        user = self.scope.get("user")
        role = str(getattr(user, "role", "") or "").upper()
        is_allowed = (
            getattr(user, "is_authenticated", False)
            and (
                role in {"COORDINATOR", "STAFF"}
                or getattr(user, "is_superuser", False)
            )
        )

        if not is_allowed:
            await self.close(code=4401)
            return

        self.group_name = "notifications"
        self.user_group_name = f"user_{user.id}"

        # Add client to global and user-specific notification groups
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)
        await self.accept()

    # Called when WebSocket client disconnects
    async def disconnect(self, close_code):
        # Remove client from notification groups
        group_name = getattr(self, "group_name", None)
        if group_name:
            await self.channel_layer.group_discard(group_name, self.channel_name)

        user_group_name = getattr(self, "user_group_name", None)
        if user_group_name:
            await self.channel_layer.group_discard(user_group_name, self.channel_name)

    # Handler for 'duty_update' messages sent from backend
    async def duty_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "duty_update",
            "title": event.get("title", "Roster Updated"),
            "message": event.get("message", "Your exam duty roster has been updated."),
            "version": event.get("version"),
        }))

    # Fallback handler if backend sends type='notification'
    async def notification(self, event):
        await self.duty_update(event)