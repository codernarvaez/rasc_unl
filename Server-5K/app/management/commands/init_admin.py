"""
Comando idempotente para crear el superusuario inicial desde variables de entorno.

Variables leídas:
  - DJANGO_SUPERUSER_USERNAME
  - DJANGO_SUPERUSER_PASSWORD
  - DJANGO_SUPERUSER_EMAIL (opcional, default: admin@unl.edu.ec)
"""

import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Crea el superusuario inicial de forma idempotente si están definidas las variables en .env'

    def handle(self, *args, **options):
        username = (os.getenv('DJANGO_SUPERUSER_USERNAME') or '').strip()
        password = os.getenv('DJANGO_SUPERUSER_PASSWORD') or ''
        email = (os.getenv('DJANGO_SUPERUSER_EMAIL') or 'admin@unl.edu.ec').strip()

        if not username or not password:
            self.stdout.write(
                self.style.NOTICE(
                    '[init_admin] DJANGO_SUPERUSER_USERNAME / DJANGO_SUPERUSER_PASSWORD no definidos; omitiendo.'
                )
            )
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.SUCCESS(f"[init_admin] El superusuario '{username}' ya existe; sin cambios.")
            )
            return

        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write(
            self.style.SUCCESS(f"[init_admin] Superusuario '{username}' creado exitosamente.")
        )
