from django.urls import path
from . import views

urlpatterns = [
    # Provider onboarding
    path('onboard/', views.onboard, name='provider_onboard'),
    path('onboard/submit/', views.onboard_submit, name='provider_onboard_submit'),
    path('onboard/upload/', views.upload_file, name='provider_upload_file'),
    
    # Provider dashboard and profile
    path('dashboard/', views.provider_dashboard, name='provider_dashboard'),
    path('profile/', views.provider_profile, name='provider_profile'),
    path('services/', views.provider_services, name='provider_services'),
    path('bookings/', views.provider_bookings, name='provider_bookings'),
    path('reviews/', views.provider_reviews, name='provider_reviews'),
    path('earnings/', views.earnings_report, name='provider_earnings'),
    
    # Provider preview (public)
    path('preview/<int:provider_id>/', views.provider_preview, name='provider_preview'),
    
    # Service management
    path('services/add/', views.add_service, name='add_service'),
    path('services/delete/<int:service_id>/', views.delete_service, name='delete_service'),
    
    # Admin approval routes
    path('admin/approvals/', views.admin_provider_approval, name='admin_provider_approval'),
    path('admin/approve/<int:provider_id>/', views.approve_provider, name='approve_provider'),
    path('admin/reject/<int:provider_id>/', views.reject_provider, name='reject_provider'),
]