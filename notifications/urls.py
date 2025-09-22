from django.urls import path
from . import views

urlpatterns = [
    path('', views.notification_list, name='notification_list'),
    path('api/', views.get_notifications, name='get_notifications'),
    path('api/read/', views.mark_as_read, name='mark_all_read'),
    path('api/read/<int:notification_id>/', views.mark_as_read, name='mark_as_read'),
    path('api/delete/<int:notification_id>/', views.delete_notification, name='delete_notification'),
    path('api/clear/', views.clear_all, name='clear_all_notifications'),
]