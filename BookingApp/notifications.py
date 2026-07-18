"""
notifications.py – Email notifications for GrabYourPopcorn.
Email uses Django's email backend (console in dev, SMTP in prod).
"""
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def _html_wrap(title, body_html):
    """Wrap content in a branded HTML email shell."""
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Arial, sans-serif; background:#0d0d14; margin:0; padding:20px; }}
    .card {{ background:#1a1a2e; border-radius:12px; max-width:600px; margin:0 auto; overflow:hidden; }}
    .header {{ background:linear-gradient(135deg,#dc143c,#a50e2d); padding:30px; text-align:center; }}
    .header h1 {{ color:#fff; margin:0; font-size:26px; letter-spacing:1px; }}
    .header p  {{ color:rgba(255,255,255,.7); margin:6px 0 0; }}
    .body {{ padding:30px; color:#e0e0e0; }}
    .body h2 {{ color:#f5a623; margin-top:0; }}
    .info-row {{ display:flex; justify-content:space-between; padding:10px 0;
                 border-bottom:1px solid rgba(255,255,255,.08); }}
    .info-row span:first-child {{ color:#9090a0; }}
    .info-row span:last-child  {{ color:#fff; font-weight:600; }}
    .badge {{ display:inline-block; background:#dc143c; color:#fff; border-radius:6px;
              padding:4px 12px; font-size:13px; margin-top:8px; }}
    .footer {{ background:#0d0d14; text-align:center; padding:20px; color:#60607a; font-size:12px; }}
    .btn {{ display:inline-block; background:#dc143c; color:#fff; padding:12px 28px;
            border-radius:8px; text-decoration:none; font-weight:700; margin-top:16px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>🍿 GrabYourPopcorn</h1>
      <p>Your Premium Movie Ticketing Platform</p>
    </div>
    <div class="body">
      <h2>{title}</h2>
      {body_html}
    </div>
    <div class="footer">
      &copy; 2025 GrabYourPopcorn. All rights reserved.<br>
      This is an automated email. Please do not reply.
    </div>
  </div>
</body>
</html>"""


def send_welcome_email(user):
    """Send a welcome email after signup."""
    try:
        name = user.first_name or user.username
        body = f"""
        <p>Hey <strong>{name}</strong> 👋</p>
        <p>Welcome to <strong>GrabYourPopcorn</strong> — your one-stop destination for booking movie tickets!</p>
        <p>You can now:</p>
        <ul style="color:#9090a0;line-height:2;">
          <li>Browse the latest movies</li>
          <li>Pick your favourite seats</li>
          <li>Pay securely online</li>
          <li>Get instant booking confirmations</li>
        </ul>
        <p>Grab your popcorn and enjoy the show! 🎬🍿</p>
        """
        send_mail(
            subject='Welcome to GrabYourPopcorn! 🍿',
            message=f"Welcome {name}! Your account has been created successfully.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=_html_wrap("Welcome Aboard!", body),
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Welcome email failed for {user.email}: {e}")


def send_booking_confirmation(booking):
    """Send booking confirmation email after successful payment."""
    try:
        show  = booking.show
        seats = ', '.join(booking.get_seat_labels())
        body  = f"""
        <p>Your booking is <span class="badge">CONFIRMED ✓</span></p>
        <div class="info-row"><span>Booking Ref</span><span>{booking.get_booking_ref()}</span></div>
        <div class="info-row"><span>Movie</span><span>{show.movie.title}</span></div>
        <div class="info-row"><span>Date & Time</span><span>{show.show_date.strftime('%d %b %Y')}, {show.show_time.strftime('%I:%M %p')}</span></div>
        <div class="info-row"><span>Theatre</span><span>{show.screen.theatre.name}</span></div>
        <div class="info-row"><span>Screen</span><span>{show.screen.name}</span></div>
        <div class="info-row"><span>Seats</span><span>{seats}</span></div>
        <div class="info-row"><span>Total Paid</span><span>₹{booking.total_amount}</span></div>
        <p style="margin-top:20px;color:#9090a0;font-size:13px;">
          Please arrive 15 minutes before showtime. Carry a valid photo ID.
        </p>
        """
        send_mail(
            subject=f'Booking Confirmed – {show.movie.title} | {booking.get_booking_ref()}',
            message=f"Booking confirmed for {show.movie.title} on {show.show_date}. Ref: {booking.get_booking_ref()}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.user.email],
            html_message=_html_wrap("Booking Confirmed! 🎟️", body),
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Confirmation email failed for booking {booking.id}: {e}")


def send_cancellation_email(booking):
    """Send cancellation notice email."""
    try:
        show = booking.show
        body = f"""
        <p>Your booking has been <span class="badge" style="background:#f59e0b;">CANCELLED</span></p>
        <div class="info-row"><span>Booking Ref</span><span>{booking.get_booking_ref()}</span></div>
        <div class="info-row"><span>Movie</span><span>{show.movie.title}</span></div>
        <div class="info-row"><span>Date & Time</span><span>{show.show_date.strftime('%d %b %Y')}, {show.show_time.strftime('%I:%M %p')}</span></div>
        <div class="info-row"><span>Refund Amount</span><span>₹{booking.total_amount}</span></div>
        <p style="margin-top:20px;color:#9090a0;font-size:13px;">
          Refund (if applicable) will be processed to the original payment method within 5–7 business days.
        </p>
        """
        send_mail(
            subject=f'Booking Cancelled – {show.movie.title} | {booking.get_booking_ref()}',
            message=f"Booking {booking.get_booking_ref()} for {show.movie.title} has been cancelled.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.user.email],
            html_message=_html_wrap("Booking Cancelled", body),
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Cancellation email failed for booking {booking.id}: {e}")


def get_sms_text_confirmation(booking):
    """Return the SMS text for booking confirmation (logged to console)."""
    show  = booking.show
    seats = ', '.join(booking.get_seat_labels())
    return (
        f"GrabYourPopcorn: Booking CONFIRMED!\n"
        f"Ref: {booking.get_booking_ref()}\n"
        f"Movie: {show.movie.title}\n"
        f"Date: {show.show_date.strftime('%d %b %Y')} {show.show_time.strftime('%I:%M %p')}\n"
        f"Seats: {seats}\n"
        f"Venue: {show.screen.theatre.name}\n"
        f"Enjoy the show! 🍿"
    )


def get_sms_text_cancellation(booking):
    """Return the SMS text for booking cancellation (logged to console)."""
    show = booking.show
    return (
        f"GrabYourPopcorn: Booking CANCELLED\n"
        f"Ref: {booking.get_booking_ref()}\n"
        f"Movie: {show.movie.title}\n"
        f"Refund of ₹{booking.total_amount} will be processed in 5–7 business days."
    )
