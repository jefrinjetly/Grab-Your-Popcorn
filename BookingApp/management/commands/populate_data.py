from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from BookingApp.models import (Movie, Theatre, Screen, Seat, Show, UserProfile)
from datetime import date, time, timedelta
import random

MOVIES = [
    {'title':'Kalki 2898 AD','genre':'Sci-Fi','languages':'Telugu, Tamil, Hindi, Malayalam','duration_minutes':180,'rating':'UA','director':'Nag Ashwin','cast':'Prabhas, Deepika Padukone, Amitabh Bachchan','description':'A mythological sci-fi epic set in a dystopian future where the world awaits the arrival of Kalki, the final avatar of Vishnu.','poster_image':'images/Prabhas Kalki2898AD Poster Design - Nagashwin Directoral.jpg','is_featured':True},
    {'title':'Deadpool & Wolverine','genre':'Action','languages':'English, Hindi, Tamil, Telugu','duration_minutes':128,'rating':'UA16+','director':'Shawn Levy','cast':'Ryan Reynolds, Hugh Jackman','description':'Deadpool and Wolverine team up in this wild MCU adventure that changes everything.','poster_image':'images/Deadpool & Wolverine poster design.jpg','is_featured':True},
    {'title':'Pushpa 2','genre':'Action','languages':'Telugu, Hindi, Tamil, Malayalam','duration_minutes':185,'rating':'UA','director':'Sukumar','cast':'Allu Arjun, Rashmika Mandanna, Fahadh Faasil','description':'Pushpa Raj returns with a vengeance in the explosive sequel to the blockbuster original.','poster_image':'images/Pushpa 2.jpg','is_featured':True},
    {'title':'Kung Fu Panda 4','genre':'Animation','languages':'English, Hindi, Tamil, Telugu','duration_minutes':94,'rating':'U','director':'Mike Mitchell','cast':'Jack Black, Awkwafina, Viola Davis','description':'Po must train a new Dragon Warrior as he faces his greatest villain yet.','poster_image':'images/Kung Fu Panda 4 (2024).jpg','is_featured':False},
    {'title':'Indian 2','genre':'Action','languages':'Tamil, Telugu, Hindi, Malayalam','duration_minutes':165,'rating':'UA','director':'Shankar','cast':'Kamal Haasan, Rakul Preet Singh','description':'Senapathy is back to eliminate corruption in the most unexpected way.','poster_image':'images/Indian 2.jpg','is_featured':False},
    {'title':'Bazooka','genre':'Thriller','languages':'Malayalam, Tamil, Telugu, Hindi','duration_minutes':148,'rating':'UA','director':'Deeno Dennis','cast':'Mammootty, Gautham Vasudev Menon','description':'A retired cop uncovers a massive conspiracy that shakes the entire nation.','poster_image':'images/Bazooka.jpg','is_featured':True},
    {'title':'Godzilla x Kong','genre':'Action','languages':'English, Tamil, Hindi, Telugu','duration_minutes':115,'rating':'UA13+','director':'Adam Wingard','cast':'Rebecca Hall, Brian Tyree Henry','description':'Two titans, Godzilla and Kong, team up against a colossal undiscovered threat.','poster_image':'images/Godzilla And Kong_ The New Empire (2024).jpg','is_featured':False},
    {'title':'Dune Part Two','genre':'Sci-Fi','languages':'English, Hindi, Tamil','duration_minutes':166,'rating':'UA','director':'Denis Villeneuve','cast':'Timothee Chalamet, Zendaya, Austin Butler','description':'Paul Atreides unites with the Fremen while on a warpath of revenge.','poster_image':'images/Dune_ Part Two.jpg','is_featured':True},
    {'title':'Goat Life','genre':'Drama','languages':'Malayalam, Tamil, Telugu, Hindi','duration_minutes':170,'rating':'UA','director':'Blessy','cast':'Prithviraj Sukumaran, Amala Paul','description':'The heart-rending survival story of an Indian immigrant in the Arabian desert.','poster_image':'images/goat 🐐 life.jpg','is_featured':False},
    {'title':'Venom The Last Dance','genre':'Action','languages':'English, Hindi, Tamil, Telugu','duration_minutes':109,'rating':'UA13+','director':'Kelly Marcel','cast':'Tom Hardy, Chiwetel Ejiofor','description':'Eddie and Venom are on the run. Hunted by both worlds, they must face a devastating decision.','poster_image':'images/Venom_ The Last Dance (2024) - CinemaTV.jpg','is_featured':False},
    {'title':'Inside Out 2','genre':'Animation','languages':'English, Hindi, Tamil, Telugu','duration_minutes':100,'rating':'U','director':'Kelsey Mann','cast':'Amy Poehler, Maya Hawke, Kensington Tallman','description':'Riley enters adolescence and the Headquarters of her mind must deal with brand new emotions.','poster_image':'images/Inside Out.jpg','is_featured':False},
    {'title':'Premalu','genre':'Romance','languages':'Malayalam, Tamil, Telugu','duration_minutes':149,'rating':'UA','director':'Girish AD','cast':'Naslen, Mamitha Baiju','description':'A heart-warming story of love, friendship and growing up in a new city.','poster_image':'images/Premalu.jpg','is_featured':False},
    {'title':'Hanuman','genre':'Fantasy','languages':'Telugu, Tamil, Hindi, Malayalam','duration_minutes':150,'rating':'UA','director':'Prasanth Varma','cast':'Teja Sajja, Amritha Aiyer','description':'A young man discovers he has been bestowed with superpowers of Lord Hanuman.','poster_image':'images/Hanuman.jpg','is_featured':False},
    {'title':'Animal','genre':'Action','languages':'Hindi, Telugu, Tamil, Malayalam','duration_minutes':201,'rating':'A','director':'Sandeep Reddy Vanga','cast':'Ranbir Kapoor, Anil Kapoor, Rashmika Mandanna','description':'A son\'s turbulent relationship with his powerful father leads to a bloodbath.','poster_image':'images/Ranbir Kapoor Animal First Look.jpg','is_featured':False},
    {'title':'Aavesham','genre':'Comedy','languages':'Malayalam, Tamil, Telugu','duration_minutes':171,'rating':'UA','director':'Jithu Madhavan','cast':'Fahadh Faasil, Hipzster, Roshan Shanavas','description':'Three engineering students accidentally get mixed up with a local gangster.','poster_image':'images/Aavesham movie poster.jpg','is_featured':False},
]

THEATRES = [
    {'name':'PVR Cinemas IMAX','city':'Chennai','address':'Phoenix Marketcity, Velachery','amenities':'IMAX, Parking, Food Court, VIP Lounge'},
    {'name':'INOX Multiplex','city':'Chennai','address':'Express Avenue Mall, Royapettah','amenities':'Dolby Atmos, Parking, Food Court'},
    {'name':'Cinepolis','city':'Bangalore','address':'Orion Mall, Rajajinagar','amenities':'4DX, Parking, Premium Lounge'},
    {'name':'SPI Sathyam Cinemas','city':'Chennai','address':'Royapettah High Road','amenities':'DTS, Parking, Food Court'},
    {'name':'AGS Cinemas','city':'Chennai','address':'OMR, Perungudi','amenities':'Dolby, Parking'},
]

SHOW_TIMES = [time(9,30), time(12,0), time(15,0), time(18,0), time(21,0)]

class Command(BaseCommand):
    help = 'Populate database with sample movies, theatres, screens, seats and shows'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Clearing old data...'))
        Show.objects.all().delete()
        Seat.objects.all().delete()
        Screen.objects.all().delete()
        Theatre.objects.all().delete()
        Movie.objects.all().delete()

        self.stdout.write('Creating movies...')
        movies = []
        for i, m in enumerate(MOVIES):
            movie = Movie.objects.create(
                title=m['title'], genre=m['genre'], languages=m['languages'],
                duration_minutes=m['duration_minutes'], rating=m['rating'],
                director=m['director'], cast=m['cast'], description=m['description'],
                poster_image=m['poster_image'], is_featured=m.get('is_featured', False),
                is_active=True, release_date=date.today() - timedelta(days=random.randint(0, 60)),
            )
            movies.append(movie)
        self.stdout.write(self.style.SUCCESS(f'  Created {len(movies)} movies'))

        self.stdout.write('Creating theatres and screens...')
        all_screens = []
        for t_data in THEATRES:
            theatre = Theatre.objects.create(**t_data, is_active=True)
            for scr_num in range(1, 4):
                screen = Screen.objects.create(
                    theatre=theatre, name=f'Screen {scr_num}',
                    total_rows=8, seats_per_row=12,
                )
                # Create seats: rows A-B = Recliner, C-D = Premium, E-H = Economy
                for row in 'ABCDEFGH':
                    if row in 'AB':   stype = 'Recliner'
                    elif row in 'CD': stype = 'Premium'
                    else:             stype = 'Economy'
                    for num in range(1, 13):
                        Seat.objects.create(screen=screen, row_label=row,
                                            seat_number=num, seat_type=stype)
                all_screens.append(screen)
        self.stdout.write(self.style.SUCCESS(f'  Created {len(THEATRES)} theatres, {len(all_screens)} screens'))

        self.stdout.write('Creating shows for next 14 days...')
        count = 0
        today = date.today()
        for d in range(14):
            show_date = today + timedelta(days=d)
            for movie in random.sample(movies, min(8, len(movies))):
                screens = random.sample(all_screens, min(3, len(all_screens)))
                for screen in screens:
                    times = random.sample(SHOW_TIMES, 3)
                    for t in times:
                        try:
                            Show.objects.create(
                                movie=movie, screen=screen,
                                show_date=show_date, show_time=t,
                                price_economy=150, price_premium=250, price_recliner=400,
                            )
                            count += 1
                        except Exception:
                            pass
        self.stdout.write(self.style.SUCCESS(f'  Created {count} shows'))

        # Create admin user
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', 'admin@grabyourpopcorn.com', 'admin123')
            UserProfile.objects.create(user=admin, phone='9999999999')
            self.stdout.write(self.style.SUCCESS('  Created superuser: admin / admin123'))

        self.stdout.write(self.style.SUCCESS('\n[OK] Database populated successfully!'))
        self.stdout.write('   Visit http://127.0.0.1:8000/ to see your app')
        self.stdout.write('   Admin: http://127.0.0.1:8000/admin/  (admin / admin123)')
