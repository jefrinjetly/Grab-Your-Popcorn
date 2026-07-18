from django.db import models
from django.contrib.auth.models import User
import uuid

# ── UserProfile ──────────────────────────────────────────────────────────────
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username}'s Profile"

# ── Movie ────────────────────────────────────────────────────────────────────
GENRE_CHOICES = [
    ('Action','Action'),('Adventure','Adventure'),('Animation','Animation'),
    ('Comedy','Comedy'),('Crime','Crime'),('Drama','Drama'),
    ('Fantasy','Fantasy'),('Horror','Horror'),('Romance','Romance'),
    ('Sci-Fi','Sci-Fi'),('Thriller','Thriller'),('Family','Family'),
]
RATING_CHOICES = [('U','U'),('UA','UA'),('UA12+','UA12+'),('UA13+','UA13+'),('UA16+','UA16+'),('A','A')]

class Movie(models.Model):
    title           = models.CharField(max_length=200)
    genre           = models.CharField(max_length=50, choices=GENRE_CHOICES, default='Action')
    languages       = models.CharField(max_length=200, default='English')
    duration_minutes= models.IntegerField(default=120)
    rating          = models.CharField(max_length=10, choices=RATING_CHOICES, default='UA')
    description     = models.TextField()
    cast            = models.TextField(blank=True)
    director        = models.CharField(max_length=100, blank=True)
    release_date    = models.DateField()
    poster_image    = models.CharField(max_length=300, blank=True)  # static relative path
    trailer_url     = models.URLField(blank=True)
    is_active       = models.BooleanField(default=True)
    is_featured     = models.BooleanField(default=False)
    created_at      = models.DateTimeField(auto_now_add=True)

    def __str__(self): return self.title

    def get_languages_list(self):
        return [l.strip() for l in self.languages.split(',')]

    def get_duration_display_str(self):
        h, m = divmod(self.duration_minutes, 60)
        return f"{h}h {m}m" if h else f"{m}m"

# ── Theatre & Screen ─────────────────────────────────────────────────────────
class Theatre(models.Model):
    name       = models.CharField(max_length=200)
    city       = models.CharField(max_length=100)
    address    = models.TextField()
    amenities  = models.CharField(max_length=300, blank=True)
    is_active  = models.BooleanField(default=True)

    def __str__(self): return f"{self.name}, {self.city}"

SEAT_TYPE_CHOICES = [('Economy','Economy'),('Premium','Premium'),('Recliner','Recliner')]

class Screen(models.Model):
    theatre     = models.ForeignKey(Theatre, on_delete=models.CASCADE, related_name='screens')
    name        = models.CharField(max_length=50)
    total_rows  = models.IntegerField(default=10)
    seats_per_row = models.IntegerField(default=12)

    def __str__(self): return f"{self.theatre.name} – {self.name}"

# ── Seat ─────────────────────────────────────────────────────────────────────
class Seat(models.Model):
    screen      = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name='seats')
    row_label   = models.CharField(max_length=5)
    seat_number = models.IntegerField()
    seat_type   = models.CharField(max_length=20, choices=SEAT_TYPE_CHOICES, default='Economy')
    is_active   = models.BooleanField(default=True)

    class Meta:
        unique_together = ['screen','row_label','seat_number']
        ordering        = ['row_label','seat_number']

    def __str__(self):
        return f"{self.screen} – {self.row_label}{self.seat_number} ({self.seat_type})"

    def get_label(self): return f"{self.row_label}{self.seat_number}"

# ── Show ─────────────────────────────────────────────────────────────────────
class Show(models.Model):
    movie           = models.ForeignKey(Movie,  on_delete=models.CASCADE, related_name='shows')
    screen          = models.ForeignKey(Screen, on_delete=models.CASCADE, related_name='shows')
    show_date       = models.DateField()
    show_time       = models.TimeField()
    price_economy   = models.DecimalField(max_digits=8, decimal_places=2, default=150.00)
    price_premium   = models.DecimalField(max_digits=8, decimal_places=2, default=250.00)
    price_recliner  = models.DecimalField(max_digits=8, decimal_places=2, default=400.00)
    is_active       = models.BooleanField(default=True)

    class Meta:
        ordering        = ['show_date','show_time']
        unique_together = ['screen','show_date','show_time']

    def __str__(self):
        return f"{self.movie.title} | {self.screen.theatre.name} | {self.show_date} {self.show_time}"

    def get_available_count(self):
        total  = self.screen.seats.filter(is_active=True).count()
        booked = BookedSeat.objects.filter(
            booking__show=self, booking__status__in=['Confirmed','Pending']).count()
        return total - booked

    def get_price(self, seat_type):
        mapping = {'Economy': self.price_economy, 'Premium': self.price_premium, 'Recliner': self.price_recliner}
        return mapping.get(seat_type, self.price_economy)

# ── Booking ──────────────────────────────────────────────────────────────────
BOOKING_STATUS = [('Pending','Pending'),('Confirmed','Confirmed'),('Cancelled','Cancelled'),('Failed','Failed')]

class Booking(models.Model):
    user               = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    show               = models.ForeignKey(Show, on_delete=models.CASCADE, related_name='bookings')
    booking_id         = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status             = models.CharField(max_length=20, choices=BOOKING_STATUS, default='Pending')
    total_amount       = models.DecimalField(max_digits=10, decimal_places=2)
    convenience_fee    = models.DecimalField(max_digits=8, decimal_places=2, default=30.00)
    booked_at          = models.DateTimeField(auto_now_add=True)
    cancelled_at       = models.DateTimeField(null=True, blank=True)
    cancellation_reason= models.TextField(blank=True)

    def __str__(self): return f"GYP-{str(self.booking_id)[:8].upper()}"

    def get_booking_ref(self): return f"GYP{str(self.booking_id)[:8].upper()}"

    def get_seat_labels(self):
        return [bs.seat.get_label() for bs in self.booked_seats.all()]

# ── BookedSeat ───────────────────────────────────────────────────────────────
class BookedSeat(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='booked_seats')
    seat    = models.ForeignKey(Seat,    on_delete=models.CASCADE)
    price   = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self): return f"{self.booking.get_booking_ref()} – {self.seat.get_label()}"

# ── Payment ───────────────────────────────────────────────────────────────────
PAYMENT_STATUS = [('Pending','Pending'),('Success','Success'),('Failed','Failed'),('Refunded','Refunded')]

class Payment(models.Model):
    booking              = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    razorpay_order_id    = models.CharField(max_length=100, blank=True)
    razorpay_payment_id  = models.CharField(max_length=100, blank=True)
    razorpay_signature   = models.CharField(max_length=300, blank=True)
    amount               = models.DecimalField(max_digits=10, decimal_places=2)
    status               = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='Pending')
    payment_method       = models.CharField(max_length=50, blank=True)
    created_at           = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Payment {self.booking.get_booking_ref()} – {self.status}"