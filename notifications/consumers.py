import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from .models import Notification

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        self.notification_group_name = f'notifications_{self.user.id}'
        
        # Check if user is authenticated
        if self.user == AnonymousUser():
            await self.close()
            return
        
        # Join notification group
        await self.channel_layer.group_add(
            self.notification_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send current unread count
        unread_count = await self.get_unread_count()
        await self.send(text_data=json.dumps({
            'type': 'update_count',
            'unread_count': unread_count
        }))

    async def disconnect(self, close_code):
        # Leave notification group
        if hasattr(self, 'notification_group_name'):
            await self.channel_layer.group_discard(
                self.notification_group_name,
                self.channel_name
            )

    async def send_notification(self, event):
        """Send notification to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'new_notification',
            'notification': event['notification'],
            'unread_count': event['unread_count']
        }))

    async def update_count(self, event):
        """Send updated count to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'update_count',
            'unread_count': event['unread_count']
        }))

    @database_sync_to_async
    def get_unread_count(self):
        """Get unread notification count"""
        return Notification.objects.filter(user=self.user, is_read=False).count()