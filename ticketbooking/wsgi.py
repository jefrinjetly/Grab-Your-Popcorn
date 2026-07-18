"""
WSGI config for ticketbooking project.

It exposes the WSGI callable as a module-level variable named `application`.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ticketbooking.settings')

# Automatic DB setup for Vercel Serverless /tmp writeable database
if "VERCEL" in os.environ:
    db_path = "/tmp/db.sqlite3"
    if not os.path.exists(db_path):
        import django
        django.setup()
        from django.core.management import call_command
        
        # Run migrations
        print("Vercel Deployment: Running database migrations...")
        call_command('migrate', interactive=False)
        
        # Seed database
        print("Vercel Deployment: Seeding database with movies & shows...")
        try:
            call_command('populate_data', interactive=False)
        except Exception as e:
            print(f"Error seeding database: {e}")

application = get_wsgi_application()
app = application
