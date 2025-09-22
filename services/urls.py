from django.urls import path
from . import views

urlpatterns = [
    path('', views.service_list, name='service_list'),
    path('categories/', views.category_list, name='category_list'),
    path('category/<slug:category_slug>/', views.services_by_category, name='services_by_category'),
    path('service/<slug:slug>/', views.service_detail, name='service_detail'),
    path('api/service/<slug:slug>/', views.service_detail_json, name='service_detail_json'),
]