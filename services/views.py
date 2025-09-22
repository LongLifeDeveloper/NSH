from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from django.views.decorators.http import require_GET
from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
import json

from .models import Service, Category
from .forms import ServiceSearchForm
from providers.models import ProviderProfile
def home(request):
    """Home page view"""
    categories = Category.objects.annotate(
        service_count=Count('services', filter=Q(services__is_active=True))
    ).filter(service_count__gt=0)[:8]
    
    featured_services = Service.objects.filter(
        is_active=True,
        provider__is_approved=True
    ).order_by('?')[:8]  # Random 8 services
    
    context = {
        'categories': categories,
        'featured_services': featured_services,
    }
    
    return render(request, 'services/home.html', context)
@require_GET
def service_list(request):
    """Service listing with search and filtering"""
    form = ServiceSearchForm(request.GET or None)
    services = Service.objects.filter(is_active=True)
    
    # Apply filters
    if form.is_valid():
        query = form.cleaned_data.get('q')
        category = form.cleaned_data.get('category')
        min_price = form.cleaned_data.get('min_price')
        max_price = form.cleaned_data.get('max_price')
        
        if query:
            services = services.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(provider__title__icontains=query) |
                Q(category__name__icontains=query)
            )
        
        if category:
            services = services.filter(category=category)
        
        if min_price:
            services = services.filter(price__gte=min_price)
        
        if max_price:
            services = services.filter(price__lte=max_price)
    
    # Location-based filtering (if coordinates provided)
    lat = request.GET.get('lat')
    lng = request.GET.get('lng')
    radius = request.GET.get('radius', 10)  # Default 10km radius
    
    if lat and lng:
        try:
            user_location = Point(float(lng), float(lat), srid=4326)
            services = services.annotate(
                distance=Distance('provider__user__profile__location', user_location)
            ).filter(distance__lte=radius * 1000)  # Convert km to meters
        except (ValueError, TypeError):
            pass
    
    # Ordering
    ordering = request.GET.get('ordering', '-created_at')
    if ordering in ['price', '-price', 'created_at', '-created_at']:
        services = services.order_by(ordering)
    
    # Pagination
    paginator = Paginator(services, 12)  # 12 services per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'services': page_obj,
        'form': form,
        'categories': Category.objects.all(),
        'total_services': services.count(),
    }
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # AJAX request - return HTML fragment
        return render(request, 'services/service_list_fragment.html', context)
    
    return render(request, 'services/service_list.html', context)

def service_detail(request, slug):
    """Service detail view - returns HTML fragment for modal"""
    service = get_object_or_404(Service, slug=slug, is_active=True)
    
    # Get similar services
    similar_services = Service.objects.filter(
        category=service.category,
        is_active=True
    ).exclude(id=service.id)[:4]
    
    context = {
        'service': service,
        'similar_services': similar_services,
    }
    
    return render(request, 'services/service_detail_modal.html', context)

def service_detail_json(request, slug):
    """Service detail API endpoint for AJAX requests"""
    service = get_object_or_404(Service, slug=slug, is_active=True)
    
    data = {
        'id': service.id,
        'title': service.title,
        'description': service.description,
        'price': float(service.price),
        'duration_hours': service.duration_hours,
        'provider': {
            'id': service.provider.id,
            'name': service.provider.user.get_full_name() or service.provider.user.username,
            'title': service.provider.title,
            'rating': service.provider.rating,
        },
        'category': service.category.name,
        'avg_rating': service.get_avg_rating(),
        'review_count': service.get_review_count(),
    }
    
    return JsonResponse(data)

def category_list(request):
    """Category listing view"""
    categories = Category.objects.annotate(
        service_count=Count('services', filter=Q(services__is_active=True))
    ).filter(service_count__gt=0)
    
    return render(request, 'services/category_list.html', {'categories': categories})

def services_by_category(request, category_slug):
    """Services filtered by category"""
    category = get_object_or_404(Category, slug=category_slug)
    services = Service.objects.filter(category=category, is_active=True)
    
    # Pagination
    paginator = Paginator(services, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'category': category,
        'services': page_obj,
        'total_services': services.count(),
    }
    
    return render(request, 'services/services_by_category.html', context)