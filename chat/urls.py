from django.urls import path
from . import views

urlpatterns = [
    path('booking/<int:booking_id>/', views.chat_room, name='chat_room'),
    path('api/booking/<int:booking_id>/send/', views.send_message, name='send_message'),
    path('api/booking/<int:booking_id>/read/', views.mark_messages_read, name='mark_messages_read'),
    path('api/booking/<int:booking_id>/messages/', views.get_messages, name='get_messages'),
]