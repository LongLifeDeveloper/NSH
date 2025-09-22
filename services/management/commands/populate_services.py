from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import Profile
from providers.models import ProviderProfile, ProviderGallery
from services.models import Category, Service
from faker import Faker
import random

fake = Faker()

class Command(BaseCommand):
    help = 'Populate the database with sample services and categories'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating sample services data...')
        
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
        
        # Create provider users if they don't exist
        provider_users = []
        for i in range(10):
            username = f'provider{i+1}'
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
                    is_provider=True
                )
            provider_users.append(user)
        
        # Create provider profiles
        provider_profiles = []
        for user in provider_users:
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
            provider_profiles.append(profile)
        
        # Create services
        services_data = [
            'Faucet Repair', 'Drain Cleaning', 'Light Installation', 
            'House Cleaning', 'Wall Painting', 'Furniture Assembly',
            'Garden Maintenance', 'Appliance Repair', 'Window Cleaning',
            'Floor Tiling', 'Roof Repair', 'Deck Building'
        ]
        
        for service_name in services_data:
            for _ in range(3):  # Create 3 variations of each service
                service = Service.objects.create(
                    provider=random.choice(provider_profiles),
                    category=random.choice(categories),
                    title=f"{service_name} {fake.word()}",
                    description=fake.paragraph(),
                    price=random.randint(50, 300),
                    duration_hours=random.randint(1, 6),
                    is_active=True
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {Category.objects.count()} categories and '
                f'{Service.objects.count()} services with {ProviderProfile.objects.count()} providers'
            )
        )