from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Profile
from providers.models import ProviderProfile, ProviderGallery
from services.models import Category, Service
from bookings.models import Booking
from reviews.models import Review
from faker import Faker
import random
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Create comprehensive sample data for testing'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating comprehensive sample data...')
        fake = Faker()
        
        # Create categories
        categories_data = [
            {'name': 'Plumbing', 'icon': 'pipe'},
            {'name': 'Electrical', 'icon': 'zap'},
            {'name': 'Cleaning', 'icon': 'sparkles'},
            {'name': 'Painting', 'icon': 'paintbrush'},
            {'name': 'Carpentry', 'icon': 'hammer'},
            {'name': 'Gardening', 'icon': 'sprout'},
            {'name': 'Moving', 'icon': 'truck'},
            {'name': 'Repairs', 'icon': 'wrench'},
        ]
        
        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'icon': cat_data['icon']}
            )
            categories.append(category)
        
        # Create users
        users = []
        for i in range(20):
            username = f'user{i+1}'
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                user = User.objects.create_user(
                    username=username,
                    email=f'{username}@example.com',
                    password='testpass123',
                    first_name=fake.first_name(),
                    last_name=fake.last_name()
                )
                Profile.objects.create(
                    user=user,
                    phone=fake.phone_number()[:15],
                    city=fake.city(),
                    is_provider=random.choice([True, False])
                )
            users.append(user)
        
        # Create providers
        providers = []
        for user in users:
            if user.profile.is_provider:
                profile, created = ProviderProfile.objects.get_or_create(
                    user=user,
                    defaults={
                        'title': fake.job(),
                        'bio': fake.paragraph(),
                        'skills': ', '.join(fake.words(3)),
                        'min_price': random.randint(30, 100),
                        'is_approved': True,
                        'is_verified': True,
                        'rating': round(random.uniform(3.5, 5.0), 1)
                    }
                )
                providers.append(profile)
        
        # Create services
        services_data = [
            'Faucet Repair', 'Drain Cleaning', 'Light Installation', 
            'House Cleaning', 'Wall Painting', 'Furniture Assembly',
            'Garden Maintenance', 'Appliance Repair', 'Window Cleaning',
            'Floor Tiling', 'Roof Repair', 'Deck Building'
        ]
        
        services = []
        for service_name in services_data:
            for provider in random.sample(providers, 3):
                service = Service.objects.create(
                    provider=provider,
                    category=random.choice(categories),
                    title=f"{service_name} {fake.word()}",
                    description=fake.paragraph(),
                    price=random.randint(50, 300),
                    duration_hours=random.randint(1, 6),
                    is_active=True
                )
                services.append(service)
        
        # Create bookings
        for i in range(50):
            customer = random.choice([u for u in users if not u.profile.is_provider])
            provider = random.choice(providers)
            service = random.choice([s for s in services if s.provider == provider])
            
            booking = Booking.objects.create(
                customer=customer,
                provider=provider,
                service=service,
                scheduled_date=fake.date_between(start_date='-30d', end_date='+30d'),
                scheduled_time=datetime.strptime(f"{random.randint(9, 17)}:00", "%H:%M").time(),
                address=fake.address(),
                base_price=service.price,
                distance_km=random.uniform(1, 20),
                distance_fee=random.uniform(50, 500),
                total_amount=service.price + random.uniform(50, 500),
                status=random.choice(['pending', 'accepted', 'completed', 'cancelled'])
            )
            
            # Create reviews for completed bookings
            if booking.status == 'completed' and random.choice([True, False]):
                Review.objects.create(
                    booking=booking,
                    customer=customer,
                    provider=provider,
                    service=service,
                    rating=random.randint(3, 5),
                    title=fake.sentence() if random.choice([True, False]) else '',
                    comment=fake.paragraph(),
                    would_recommend=random.choice([True, False])
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created sample data:\n'
                f'- {User.objects.count()} users\n'
                f'- {ProviderProfile.objects.count()} providers\n'
                f'- {Service.objects.count()} services\n'
                f'- {Booking.objects.count()} bookings\n'
                f'- {Review.objects.count()} reviews'
            )
        )