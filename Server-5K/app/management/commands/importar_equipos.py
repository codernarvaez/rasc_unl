"""
Comando CLI para importar equipos y jueces desde un archivo Excel (.xlsx) o CSV (.csv).

Ejemplo:
    python manage.py importar_equipos datos_2026.xlsx --competencia "UNL 5K ACTIVATE 2026" --production
"""

import os
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from app.models import Competencia
from app.services.importacion_service import ImportacionService


class Command(BaseCommand):
    help = 'Importa jueces y equipos desde un archivo .xlsx o .csv hacia una competencia'

    def add_arguments(self, parser):
        parser.add_argument('archivo', type=str, help='Ruta al archivo .xlsx o .csv')
        parser.add_argument(
            '--competencia',
            type=str,
            required=True,
            help='Nombre de la competencia (si no existe, se crea automáticamente)',
        )
        parser.add_argument(
            '--production',
            action='store_true',
            help='Genera contraseñas aleatorias seguras de 12 caracteres',
        )
        parser.add_argument(
            '--replace',
            action='store_true',
            help='Reemplaza equipos existentes de esa competencia (si no tiene tiempos registrados)',
        )
        parser.add_argument(
            '--wipe',
            action='store_true',
            help=(
                'Borra TODAS las competencias, equipos, jueces y registros de tiempo '
                'antes de importar (no toca los usuarios administradores)'
            ),
        )
        parser.add_argument(
            '--output-dir',
            type=str,
            default='.',
            help='Directorio donde guardar el archivo de credenciales generado',
        )

    def handle(self, *args, **options):
        filepath = options['archivo']
        if not os.path.isfile(filepath):
            raise CommandError(f"No existe el archivo: {filepath}")

        with open(filepath, 'rb') as f:
            file_bytes = f.read()

        comp_name = options['competencia'].strip()
        is_prod = options['production']
        replace = options['replace']
        output_dir = options['output_dir']
        wipe = options['wipe']

        with transaction.atomic():
            if wipe:
                # Dentro de la misma transacción: si la importación falla, no se pierde nada.
                borrados = ImportacionService.limpiar_base()
                resumen_borrado = ', '.join(f"{v} {k}" for k, v in borrados.items())
                self.stdout.write(self.style.WARNING(f"Base limpiada: {resumen_borrado}"))

            competencia = Competencia.objects.filter(name__iexact=comp_name).first()
            created = False
            if competencia is None:
                competencia = Competencia.objects.create(
                    name=comp_name,
                    datetime=timezone.now() + timezone.timedelta(days=7),
                    is_active=True,
                    is_running=False,
                )
                created = True

            resultado = ImportacionService.importar_en_competencia(
                competencia=competencia,
                file_bytes=file_bytes,
                filename=os.path.basename(filepath),
                modo_produccion=is_prod,
                reemplazar_equipos=replace,
                activar_exclusiva=True,
            )

            if not resultado['exito']:
                errores = '\n  - '.join(resultado['errores'])
                raise CommandError(f"Errores de validación:\n  - {errores}")

        if created:
            self.stdout.write(self.style.SUCCESS(f"Competencia creada: {competencia.name}"))

        slug = slugify(competencia.name) or 'competencia_5k'
        os.makedirs(output_dir, exist_ok=True)
        txt_path = os.path.join(output_dir, f"credenciales_{slug}.txt")
        xlsx_path = os.path.join(output_dir, f"credenciales_{slug}.xlsx")

        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(ImportacionService.generar_credenciales_txt(resultado))

        with open(xlsx_path, 'wb') as f:
            f.write(ImportacionService.generar_credenciales_xlsx(resultado))

        self.stdout.write(
            self.style.SUCCESS(
                f"Importados {resultado['total_equipos']} equipos en '{competencia.name}'."
            )
        )
        self.stdout.write(self.style.WARNING(f"Credenciales TXT:  {txt_path}"))
        self.stdout.write(self.style.WARNING(f"Credenciales XLSX: {xlsx_path}"))
