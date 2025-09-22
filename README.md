# Neighborhood Services Hub (NSH)

A comprehensive platform connecting service providers with customers in their neighborhood.

## Features

- **User Authentication**: Secure registration and login system
- **Service Listings**: Browse and search for local services
- **Booking System**: Modal-based booking with distance-based pricing
- **Real-time Chat**: WebSocket-based messaging with moderation
- **Payment Processing**: Stripe integration and cash payments
- **Review System**: Rating and review system with sentiment analysis
- **Notifications**: Real-time notifications with WebSocket support
- **Admin Dashboard**: Provider approval and management
- **Responsive Design**: Mobile-first responsive interface

## Technology Stack

- **Backend**: Django 4.2, Django Channels, Django REST Framework
- **Frontend**: TailwindCSS, GSAP animations, Lucide icons
- **Database**: PostgreSQL (production), SQLite (development)
- **Real-time**: WebSockets via Django Channels
- **Payments**: Stripe integration
- **Deployment**: Docker, Nginx, Gunicorn, Daphne

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd NSH