from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from BookingApp import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # ── Auth ──────────────────────────────────────────────────────────────────
    path('signup/',  views.signup_view,  name='signup'),
    path('login/',   views.login_view,   name='login'),
    path('logout/',  views.logout_view,  name='logout'),
    path('profile/', views.profile_view, name='profile'),

    # ── Home & Movies ─────────────────────────────────────────────────────────
    path('',                       views.home_view,         name='home'),
    path('movie/<int:movie_id>/',  views.movie_detail_view, name='movie_detail'),

    # ── Booking Flow ──────────────────────────────────────────────────────────
    path('show/<int:show_id>/seats/',   views.select_seats_view,   name='select_seats'),
    path('show/<int:show_id>/confirm/', views.booking_confirm_view, name='booking_confirm'),

    # ── Payment ───────────────────────────────────────────────────────────────
    path('payment/create-order/',                views.create_order_view,   name='create_order'),
    path('payment/verify/',                      views.verify_payment_view, name='verify_payment'),
    path('payment/success/<uuid:booking_uuid>/', views.payment_success_view, name='payment_success'),

    # ── Bookings ──────────────────────────────────────────────────────────────
    path('my-bookings/',                          views.my_bookings_view,    name='my_bookings'),
    path('booking/<uuid:booking_uuid>/cancel/',   views.cancel_booking_view, name='cancel_booking'),
    path('booking/<uuid:booking_uuid>/ticket/',   views.ticket_view,         name='ticket'),

    # ── Static Info Pages (footer) ────────────────────────────────────────────
    path('faqs/',                views.faqs_view,                name='faqs'),
    path('cancellation-policy/', views.cancellation_policy_view, name='cancellation_policy'),
    path('contact/',             views.contact_view,             name='contact'),
    path('privacy-policy/',      views.privacy_policy_view,      name='privacy_policy'),
    path('terms/',               views.terms_view,               name='terms'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
