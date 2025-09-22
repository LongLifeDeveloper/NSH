from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from bookings.models import Booking
from chat.models import ChatRoom, Message
from services.models import Service
from providers.models import ProviderProfile
import random
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Create test chat data for development'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating test chat data...')
        
        # Get or create test users
        customer, created = User.objects.get_or_create(
            username='testcustomer',
            defaults={
                'email': 'customer@example.com',
                'first_name': 'Test',
                'last_name': 'Customer'
            }
        )
        if created:
            customer.set_password('testpass123')
            customer.save()
        
        provider_user, created = User.objects.get_or_create(
            username='testprovider',
            defaults={
                'email': 'provider@example.com',
                'first_name': 'Test',
                'last_name': 'Provider'
            }
        )
        if created:
            provider_user.set_password('testpass123')
            provider_user.save()
        
        # Create provider profile
        provider, created = ProviderProfile.objects.get_or_create(
            user=provider_user,
            defaults={
                'title': 'Professional Service Provider',
                'bio': 'I provide excellent services with years of experience',
                'skills': 'Cleaning, Repair, Maintenance',
                'min_price': 50.00,
                'is_approved': True,
                'is_verified': True,
                'rating': 4.8
            }
        )
        
        # Create service
        service, created = Service.objects.get_or_create(
            provider=provider,
            title='Home Cleaning Service',
            defaults={
                'category_id': 1,  # Assuming Cleaning category exists
                'description': 'Professional home cleaning service with attention to detail',
                'price': 80.00,
                'duration_hours': 3,
                'is_active': True
            }
        )
        
        # Create booking
        booking, created = Booking.objects.get_or_create(
            customer=customer,
            provider=provider,
            service=service,
            defaults={
                'scheduled_date': datetime.now().date() + timedelta(days=2),
                'scheduled_time': datetime.now().time(),
                'address': '123 Test Street, Test City',
                'base_price': service.price,
                'distance_km': 5.0,
                'distance_fee': 250.00,
                'total_amount': service.price + 250.00,
                'status': 'accepted'
            }
        )
        
        # Create chat room
        chat_room, created = ChatRoom.objects.get_or_create(booking=booking)
        
        # Create sample messages
        sample_messages = [
            {'sender': customer, 'text': 'Hello! I\'d like to book your cleaning service.'},
            {'sender': provider_user, 'text': 'Hi! I\'d be happy to help. When would you like me to come?'},
            {'sender': customer, 'text': 'Would this Friday at 2 PM work for you?'},
            {'sender': provider_user, 'text': 'Friday at 2 PM works perfectly for me!'},
            {'sender': customer, 'text': 'Great! I\'ll confirm the booking.'},
            {'sender': provider_user, 'text': 'Looking forward to it! Do you have any specific areas you want me to focus on?'},
            {'sender': customer, 'text': 'Mainly the kitchen and bathrooms, please.'},
            {'sender': provider_user, 'text': 'Noted! I\'ll bring all the necessary supplies.'},
        ]
        
        for msg_data in sample_messages:
            Message.objects.create(
                room=chat_room,
                sender=msg_data['sender'],
                text=msg_data['text'],
                created_at=datetime.now() - timedelta(hours=random.randint(1, 24))
            )
        
        # Create a blocked message example
        Message.objects.create(
            room=chat_room,
            sender=customer,
            text='My phone number is 123-456-7890',  # This should be blocked
            message_type='blocked'
        )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created test chat with {Message.objects.filter(room=chat_room).count()} messages\n'
                f'Booking ID: {booking.id}\n'
                f'Test customer: testcustomer / testpass123\n'
                f'Test provider: testprovider / testpass123'
            )
        )