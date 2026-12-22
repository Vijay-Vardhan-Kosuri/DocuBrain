"""WebSocket consumer for real-time workspace document processing updates."""
import json

from channels.generic.websocket import AsyncWebsocketConsumer


class ProcessingStatusConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.workspace_id = self.scope["url_route"]["kwargs"]["workspace_id"]
        self.group_name = f"processing_{self.workspace_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def processing_update(self, event):
        await self.send(text_data=json.dumps(event["payload"]))
