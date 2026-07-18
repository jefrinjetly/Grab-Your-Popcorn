from django.contrib import admin
from .models import (UserProfile, Movie, Theatre, Screen, Seat, Show,
                     Booking, BookedSeat, Payment)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display  = ['user', 'phone', 'created_at']
    search_fields = ['user__email', 'user__first_name', 'phone']


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display   = ['title', 'genre', 'languages', 'rating', 'release_date', 'is_active', 'is_featured']
    list_filter    = ['genre', 'is_active', 'is_featured', 'rating']
    search_fields  = ['title', 'director', 'cast']
    list_editable  = ['is_active', 'is_featured']
    ordering       = ['-release_date']


@admin.register(Theatre)
class TheatreAdmin(admin.ModelAdmin):
    list_display  = ['name', 'city', 'is_active']
    list_filter   = ['city', 'is_active']
    search_fields = ['name', 'city']


@admin.register(Screen)
class ScreenAdmin(admin.ModelAdmin):
    list_display  = ['name', 'theatre', 'total_rows', 'seats_per_row']
    list_filter   = ['theatre']


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display  = ['screen', 'row_label', 'seat_number', 'seat_type', 'is_active']
    list_filter   = ['seat_type', 'screen__theatre', 'is_active']


class BookedSeatInline(admin.TabularInline):
    model  = BookedSeat
    extra  = 0
    readonly_fields = ['seat', 'price']


@admin.register(Show)
class ShowAdmin(admin.ModelAdmin):
    list_display  = ['movie', 'screen', 'show_date', 'show_time',
                     'price_economy', 'price_premium', 'price_recliner', 'is_active']
    list_filter   = ['show_date', 'movie', 'screen__theatre', 'is_active']
    search_fields = ['movie__title', 'screen__theatre__name']
    ordering      = ['-show_date', 'show_time']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display  = ['get_booking_ref', 'user', 'show', 'status', 'total_amount', 'booked_at']
    list_filter   = ['status', 'booked_at']
    search_fields = ['user__email', 'booking_id']
    inlines       = [BookedSeatInline]
    readonly_fields = ['booking_id', 'booked_at']

    def get_booking_ref(self, obj): return obj.get_booking_ref()
    get_booking_ref.short_description = 'Booking Ref'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display  = ['booking', 'amount', 'status', 'payment_method', 'created_at']
    list_filter   = ['status']
    search_fields = ['booking__booking_id', 'razorpay_payment_id']
    readonly_fields = ['razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature', 'created_at']
