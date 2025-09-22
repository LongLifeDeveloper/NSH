from django.urls import path
from . import views

urlpatterns = [
    path('create/<int:service_id>/', views.create_booking, name='create_booking'),
    path('<int:booking_id>/', views.booking_detail, name='booking_detail'),
    path('<int:booking_id>/success/', views.booking_success, name='booking_success'),
    path('<int:booking_id>/status/', views.update_booking_status, name='update_booking_status'),
    path('', views.booking_list, name='booking_list'),
]