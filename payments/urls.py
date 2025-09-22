from django.urls import path
from . import views

urlpatterns = [
    path('stripe/create/<int:booking_id>/', views.create_stripe_payment, name='create_stripe_payment'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
    path('success/<int:booking_id>/', views.payment_success, name='payment_success'),
    path('failure/<int:booking_id>/', views.payment_failure, name='payment_failure'),
    path('cash/confirm/<int:booking_id>/', views.confirm_cash_payment, name='confirm_cash_payment'),
    path('payout/request/', views.payout_request, name='payout_request'),
    path('history/', views.payment_history, name='payment_history'),
]