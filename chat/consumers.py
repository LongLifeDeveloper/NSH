import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from .models import ChatRoom, Message
from notifications.models import Notification

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'chat_{self.room_name}'
        
        # Check if user is authenticated
        if self.scope['user'] == AnonymousUser():
            await self.close()
            return
        
        # Get chat room and check permissions
        self.room = await self.get_chat_room()
        if not self.room or not await self.user_can_access():
            await self.close()
            return
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send join notification
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'system_message',
                'message': f"{self.scope['user'].username} joined the chat",
                'user_id': self.scope['user'].id
            }
        )

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        
        # Send leave notification
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'system_message',
                    'message': f"{self.scope['user'].username} left the chat",
                    'user_id': self.scope['user'].id
                }
            )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get('type')
        
        if message_type == 'message':
            message_text = text_data_json['message']
            
            # Save message to database
            message = await self.save_message(message_text)
            
            if message:
                # Send message to room group
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'chat_message',
                        'message': message_text,
                        'message_id': message.id,
                        'sender_id': self.scope['user'].id,
                        'sender_name': self.scope['user'].username,
                        'timestamp': message.created_at.isoformat(),
                        'message_type': message.message_type
                    }
                )
                
                # Create notification for the other participant
                await self.create_notification(message)
        
        elif message_type == 'typing':
            # Broadcast typing indicator
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing_indicator',
                    'user_id': self.scope['user'].id,
                    'user_name': self.scope['user'].username,
                    'is_typing': text_data_json['is_typing']
                }
            )
        
        elif message_type == 'read_receipt':
            # Mark messages as read
            await self.mark_messages_as_read(text_data_json.get('message_ids', []))

    async def chat_message(self, event):
        """Receive message from room group and send to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'message_id': event['message_id'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'timestamp': event['timestamp'],
            'message_type': event['message_type']
        }))

    async def system_message(self, event):
        """Send system message to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'system',
            'message': event['message'],
            'user_id': event['user_id']
        }))

    async def typing_indicator(self, event):
        """Send typing indicator to WebSocket"""
        await self.send(text_data=json.dumps({
            'type': 'typing',
            'user_id': event['user_id'],
            'user_name': event['user_name'],
            'is_typing': event['is_typing']
        }))

    @database_sync_to_async
    def get_chat_room(self):
        """Get chat room from database"""
        try:
            return ChatRoom.objects.get(booking__id=self.room_name)
        except ChatRoom.DoesNotExist:
            return None

    @database_sync_to_async
    def user_can_access(self):
        """Check if user can access this chat room"""
        return self.room.user_can_access(self.scope['user'])

    @database_sync_to_async
    def save_message(self, message_text):
        """Save message to database"""
        try:
            message = Message.objects.create(
                room=self.room,
                sender=self.scope['user'],
                text=message_text
            )
            return message
        except ValidationError:
            # Create blocked message notification
            blocked_message = Message.objects.create(
                room=self.room,
                sender=self.scope['user'],
                text="[Message blocked: Contains prohibited content]",
                message_type='blocked'
            )
            return blocked_message

    @database_sync_to_async
    def create_notification(self, message):
        """Create notification for the other participant"""
        participants = self.room.get_participants()
        other_participants = [p for p in participants if p != self.scope['user']]
        
        for participant in other_participants:
            Notification.objects.create(
                user=participant,
                title="New Message",
                message=f"You have a new message in your chat for booking #{self.room.booking.id}",
                notification_type="message",
                related_id=message.id
            )

    @database_sync_to_async
    def mark_messages_as_read(self, message_ids):
        """Mark messages as read"""
        Message.objects.filter(
            id__in=message_ids,
            room=self.room,
            sender__ne=self.scope['user']  # Only mark others' messages as read
        ).update(is_read=True)