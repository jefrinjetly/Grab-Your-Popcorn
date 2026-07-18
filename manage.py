#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# ── PyMySQL as a drop-in replacement for MySQLdb ─────────────────────────────
# Must be patched BEFORE Django imports anything, so it is registered in
# sys.modules as 'MySQLdb' before django.db.backends.mysql.base tries to load it.
try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    pass


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ticketbooking.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
