import json, hmac, hashlib, logging
from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from django.utils import timezone

from .models import Movie, Theatre, Show, Seat, Booking, BookedSeat, Payment, UserProfile
from .forms  import SignupForm, LoginForm, ProfileUpdateForm
from .notifications import (send_welcome_email, send_booking_confirmation,
                             send_cancellation_email, get_sms_text_confirmation,
                             get_sms_text_cancellation)

logger = logging.getLogger(__name__)

# ── Razorpay (optional) ───────────────────────────────────────────────────────
try:
    import razorpay
    _rzp = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    RAZORPAY_OK = True
except Exception:
    _rzp = None
    RAZORPAY_OK = False


# ═══════════════════════════════════════════════════════════════════════════════
# AUTH VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        try:
            send_welcome_email(user)
        except Exception:
            pass
        messages.success(request, f"Welcome, {user.first_name or user.username}! Your account has been created.")
        return redirect('home')
    return render(request, 'signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect(request.GET.get('next', 'home'))
        else:
            messages.error(request, "Invalid email or password. Please try again.")
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You've been logged out. See you soon!")
    return redirect('home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = ProfileUpdateForm(request.POST or None, instance=profile, user=request.user)
    if request.method == 'POST' and form.is_valid():
        request.user.first_name = form.cleaned_data['first_name']
        request.user.last_name  = form.cleaned_data.get('last_name', '')
        request.user.email      = form.cleaned_data['email']
        request.user.save()
        form.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('profile')
    return render(request, 'profile.html', {'form': form, 'profile': profile})


# ═══════════════════════════════════════════════════════════════════════════════
# HOME & MOVIE VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

def home_view(request):
    query  = request.GET.get('q', '').strip()
    genre  = request.GET.get('genre', '')
    lang   = request.GET.get('lang', '')
    movies = Movie.objects.filter(is_active=True).order_by('-is_featured', '-release_date')
    if query:
        movies = movies.filter(title__icontains=query)
    if genre:
        movies = movies.filter(genre=genre)
    if lang:
        movies = movies.filter(languages__icontains=lang)
    featured = Movie.objects.filter(is_active=True, is_featured=True).first()
    featured_movies = Movie.objects.filter(is_active=True, is_featured=True).order_by('-release_date')[:5]
    genres   = Movie.objects.filter(is_active=True).values_list('genre', flat=True).distinct()
    return render(request, 'home.html', {
        'movies': movies, 'featured': featured, 'featured_movies': featured_movies,
        'genres': genres, 'query': query, 'active_genre': genre, 'active_lang': lang,
    })


def movie_detail_view(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id, is_active=True)
    today = date.today()
    dates = [today + timedelta(days=i) for i in range(7)]
    sel_date = request.GET.get('date', str(today))
    try:
        sel_date_obj = date.fromisoformat(sel_date)
    except ValueError:
        sel_date_obj = today
    shows = (Show.objects.filter(movie=movie, show_date=sel_date_obj, is_active=True)
             .select_related('screen__theatre').order_by('screen__theatre__name', 'show_time'))
    theatres = {}
    for show in shows:
        t = show.screen.theatre
        theatres.setdefault(t, []).append(show)
    return render(request, 'movie_detail.html', {
        'movie': movie, 'dates': dates, 'sel_date': sel_date,
        'sel_date_obj': sel_date_obj, 'theatres': theatres,
    })


# ═══════════════════════════════════════════════════════════════════════════════
# SEAT SELECTION
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def select_seats_view(request, show_id):
    show   = get_object_or_404(Show, id=show_id, is_active=True)
    screen = show.screen
    seats  = screen.seats.filter(is_active=True).order_by('row_label', 'seat_number')

    booked_ids = set(
        BookedSeat.objects.filter(
            booking__show=show, booking__status__in=['Confirmed', 'Pending']
        ).values_list('seat_id', flat=True)
    )

    # Build row → seat list structure
    rows = {}
    for seat in seats:
        rows.setdefault(seat.row_label, []).append({
            'id':     seat.id,
            'number': seat.seat_number,
            'type':   seat.seat_type,
            'label':  seat.get_label(),
            'booked': seat.id in booked_ids,
            'price':  float(show.get_price(seat.seat_type)),
        })

    prices = {
        'Economy':  float(show.price_economy),
        'Premium':  float(show.price_premium),
        'Recliner': float(show.price_recliner),
    }

    return render(request, 'seat_selection.html', {
        'show': show, 'rows': rows, 'prices': prices,
        'prices_json': json.dumps(prices),
    })


# ═══════════════════════════════════════════════════════════════════════════════
# BOOKING CONFIRM
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def booking_confirm_view(request, show_id):
    show = get_object_or_404(Show, id=show_id, is_active=True)

    if request.method == 'POST':
        seat_ids = request.POST.getlist('seat_ids')
        if not seat_ids:
            messages.error(request, "Please select at least one seat.")
            return redirect('select_seats', show_id=show_id)
        request.session['selected_seat_ids'] = [int(s) for s in seat_ids]
        request.session['booking_show_id']   = show_id
        return redirect('booking_confirm', show_id=show_id)

    seat_ids = request.session.get('selected_seat_ids', [])
    if not seat_ids:
        return redirect('select_seats', show_id=show_id)

    seats = Seat.objects.filter(id__in=seat_ids, screen=show.screen)
    # Build per-seat price list for template
    seat_details = []
    for s in seats:
        seat_details.append({
            'seat': s,
            'label': s.get_label(),
            'type': s.seat_type,
            'price': float(show.get_price(s.seat_type)),
        })
    subtotal        = sum(d['price'] for d in seat_details)
    convenience_fee = round(subtotal * 0.02 + 15, 2)
    total           = round(subtotal + convenience_fee, 2)

    return render(request, 'booking_confirm.html', {
        'show': show, 'seats': seats, 'seat_details': seat_details,
        'subtotal': subtotal, 'convenience_fee': convenience_fee,
        'total': total, 'razorpay_key': settings.RAZORPAY_KEY_ID,
        'razorpay_ok': RAZORPAY_OK,
    })


# ═══════════════════════════════════════════════════════════════════════════════
# PAYMENT – CREATE ORDER
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def create_order_view(request):
    show_id  = request.session.get('booking_show_id')
    seat_ids = request.session.get('selected_seat_ids', [])
    show     = get_object_or_404(Show, id=show_id)
    seats    = Seat.objects.filter(id__in=seat_ids, screen=show.screen)

    if not seats:
        return JsonResponse({'error': 'No seats selected'}, status=400)

    subtotal        = sum(float(show.get_price(s.seat_type)) for s in seats)
    convenience_fee = round(subtotal * 0.02 + 15, 2)
    total           = round(subtotal + convenience_fee, 2)
    amount_paise    = int(total * 100)

    # Create pending booking
    booking = Booking.objects.create(
        user=request.user, show=show,
        total_amount=total, convenience_fee=convenience_fee, status='Pending',
    )
    for seat in seats:
        BookedSeat.objects.create(booking=booking, seat=seat, price=show.get_price(seat.seat_type))

    if RAZORPAY_OK:
        try:
            order = _rzp.order.create({
                'amount':   amount_paise,
                'currency': 'INR',
                'receipt':  str(booking.booking_id),
            })
            Payment.objects.create(booking=booking, razorpay_order_id=order['id'], amount=total)
            return JsonResponse({
                'order_id': order['id'], 'amount': amount_paise,
                'key': settings.RAZORPAY_KEY_ID, 'booking_id': str(booking.booking_id),
                'name': booking.user.get_full_name() or booking.user.username,
                'email': booking.user.email,
                'phone': getattr(booking.user, 'profile', None) and booking.user.profile.phone or '',
                'simulation': False,
            })
        except Exception as e:
            booking.delete()
            return JsonResponse({'error': str(e)}, status=500)
    else:
        # Simulation mode
        Payment.objects.create(booking=booking, razorpay_order_id=f'sim_{booking.booking_id}', amount=total)
        return JsonResponse({
            'order_id': f'sim_{booking.booking_id}', 'amount': amount_paise,
            'key': 'simulation', 'booking_id': str(booking.booking_id),
            'simulation': True,
        })


# ═══════════════════════════════════════════════════════════════════════════════
# PAYMENT – VERIFY / SIMULATE SUCCESS
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def verify_payment_view(request):
    data = json.loads(request.body)
    booking_uuid = data.get('booking_id')
    booking = get_object_or_404(Booking, booking_id=booking_uuid, user=request.user)
    payment = booking.payment

    if data.get('simulation'):
        _confirm_booking(booking, payment, 'sim_pay_id', 'sim_sig', 'Simulation')
        return JsonResponse({'status': 'ok', 'redirect': f'/payment/success/{booking.booking_id}/'})

    rp_payment_id = data.get('razorpay_payment_id', '')
    rp_order_id   = data.get('razorpay_order_id', '')
    rp_signature  = data.get('razorpay_signature', '')

    # Verify signature
    msg = f"{rp_order_id}|{rp_payment_id}".encode()
    expected = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), msg, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, rp_signature):  # noqa: S324
        booking.status = 'Failed'
        booking.save()
        payment.status = 'Failed'
        payment.save()
        return JsonResponse({'status': 'error', 'message': 'Signature mismatch'}, status=400)

    try:
        rp_info = _rzp.payment.fetch(rp_payment_id)
        method  = rp_info.get('method', '')
    except Exception:
        method = ''

    _confirm_booking(booking, payment, rp_payment_id, rp_signature, method)
    return JsonResponse({'status': 'ok', 'redirect': f'/payment/success/{booking.booking_id}/'})


def _confirm_booking(booking, payment, pay_id, signature, method):
    booking.status = 'Confirmed'
    booking.save()
    payment.razorpay_payment_id = pay_id
    payment.razorpay_signature  = signature
    payment.status              = 'Success'
    payment.payment_method      = method
    payment.save()
    # Clear session
    # Send notifications
    send_booking_confirmation(booking)
    sms = get_sms_text_confirmation(booking)
    logger.info(f"[SMS] To {booking.user.profile.phone if hasattr(booking.user, 'profile') else 'N/A'}: {sms}")
    print(f"\n{'='*60}\nSMS NOTIFICATION:\n{sms}\n{'='*60}\n")


@login_required
def payment_success_view(request, booking_uuid):
    booking = get_object_or_404(Booking, booking_id=booking_uuid, user=request.user)
    # Clear seat session
    request.session.pop('selected_seat_ids', None)
    request.session.pop('booking_show_id', None)
    sms_text = get_sms_text_confirmation(booking)
    return render(request, 'payment_success.html', {'booking': booking, 'sms_text': sms_text})


# ═══════════════════════════════════════════════════════════════════════════════
# MY BOOKINGS & MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
def my_bookings_view(request):
    bookings = (Booking.objects.filter(user=request.user)
                .select_related('show__movie', 'show__screen__theatre')
                .prefetch_related('booked_seats__seat')
                .order_by('-booked_at'))
    today = date.today()
    active     = [b for b in bookings if b.show.show_date >= today and b.status == 'Confirmed']
    past       = [b for b in bookings if b.show.show_date <  today and b.status == 'Confirmed']
    cancelled  = [b for b in bookings if b.status == 'Cancelled']
    return render(request, 'my_bookings.html', {
        'active': active, 'past': past, 'cancelled': cancelled,
    })


@login_required
def cancel_booking_view(request, booking_uuid):
    booking = get_object_or_404(Booking, booking_id=booking_uuid, user=request.user)
    if booking.status != 'Confirmed':
        messages.error(request, "This booking cannot be cancelled.")
        return redirect('my_bookings')
    if booking.show.show_date < date.today():
        messages.error(request, "Cannot cancel a past booking.")
        return redirect('my_bookings')
    if request.method == 'POST':
        booking.status              = 'Cancelled'
        booking.cancelled_at        = timezone.now()
        booking.cancellation_reason = request.POST.get('reason', 'User requested')
        booking.save()
        if hasattr(booking, 'payment'):
            booking.payment.status = 'Refunded'
            booking.payment.save()
        send_cancellation_email(booking)
        sms = get_sms_text_cancellation(booking)
        print(f"\n{'='*60}\nSMS NOTIFICATION:\n{sms}\n{'='*60}\n")
        messages.success(request, f"Booking {booking.get_booking_ref()} cancelled. Refund will be processed in 5\u20137 days.")
        return redirect('my_bookings')
    # Context for cancel page
    convenience_fee = float(booking.convenience_fee)
    refund_amount   = round(float(booking.total_amount) - convenience_fee, 2)
    return render(request, 'cancel_booking.html', {
        'booking': booking,
        'convenience_fee': convenience_fee,
        'refund_amount': refund_amount,
    })



@login_required
def ticket_view(request, booking_uuid):
    booking = get_object_or_404(Booking, booking_id=booking_uuid, user=request.user)
    return render(request, 'ticket.html', {'booking': booking})


# ═══════════════════════════════════════════════════════════════════════════════
# STATIC / INFO PAGES  (footer links)
# ═══════════════════════════════════════════════════════════════════════════════

def faqs_view(request):
    return render(request, 'faqs.html')

def cancellation_policy_view(request):
    return render(request, 'cancellation_policy.html')

def contact_view(request):
    submitted = False
    if request.method == 'POST':
        # Just show a success message — no email backend needed in dev
        messages.success(request, "Thanks for reaching out! We'll get back to you within 24 hours.")
        submitted = True
    return render(request, 'contact.html', {'submitted': submitted})

def privacy_policy_view(request):
    return render(request, 'privacy_policy.html')

def terms_view(request):
    return render(request, 'terms.html')
