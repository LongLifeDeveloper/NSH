from django.urls import path
from . import views

urlpatterns = [
    path('create/<int:booking_id>/', views.create_review, name='create_review'),
    path('edit/<int:review_id>/', views.edit_review, name='edit_review'),
    path('detail/<int:review_id>/', views.review_detail, name='review_detail'),
    path('delete/<int:review_id>/', views.delete_review, name='delete_review'),
    path('provider/<int:provider_id>/', views.provider_reviews, name='provider_reviews'),
]