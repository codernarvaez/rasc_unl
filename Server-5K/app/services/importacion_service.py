"""
Servicio de importación masiva de Equipos y Jueces desde Excel (.xlsx) o CSV (.csv),
y generación de plantillas y archivos de credenciales en memoria.
"""

import csv
import io
import string
import unicodedata
from typing import Any, Dict, List, Tuple

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import get_random_string


class ImportacionService:
    """Gestiona la lectura, validación e importación atómica de jueces y equipos."""

    HEADER_ALIASES = {
        'dorsal': 'dorsal',
        'numero': 'dorsal',
        'nro': 'dorsal',
        'num': 'dorsal',
        'numero_equipo': 'dorsal',
        'dorsal_equipo': 'dorsal',
        'equipo': 'equipo',
        'nombre_equipo': 'equipo',
        'equipo_nombre': 'equipo',
        'team': 'equipo',
        'categoria': 'categoria',
        'category': 'categoria',
        'juez_nombre': 'juez_nombre',
        'nombre_juez': 'juez_nombre',
        'juez': 'juez_nombre',
        'nombre': 'juez_nombre',
        'juez_apellido': 'juez_apellido',
        'apellido_juez': 'juez_apellido',
        'apellido': 'juez_apellido',
        'juez_usuario': 'juez_usuario',
        'usuario_juez': 'juez_usuario',
        'usuario': 'juez_usuario',
        'username': 'juez_usuario',
        'juez_password': 'juez_password',
        'password_juez': 'juez_password',
        'password': 'juez_password',
        'contrasena': 'juez_password',
        'clave': 'juez_password',
        'juez_email': 'juez_email',
        'email_juez': 'juez_email',
        'email': 'juez_email',
        'correo': 'juez_email',
    }

    REQUIRED_COLUMNS = ('dorsal', 'equipo', 'categoria', 'juez_nombre')

    TEMPLATE_COLUMNS = [
        'dorsal',
        'equipo',
        'categoria',
        'juez_nombre',
        'juez_apellido',
        'juez_usuario',
        'juez_password',
        'juez_email',
    ]

    TEMPLATE_EXAMPLES = [
        [1, 'Capyras', 'interfacultades', 'Alejandro', 'Ramiro', 'juez1', '', 'juez1@5k.local'],
        [2, 'Odonto Runners', 'estudiantes', 'Ana', 'Betancourt', 'juez2', '', 'juez2@5k.local'],
    ]

    @staticmethod
    def _strip_accents(text: str) -> str:
        normalized = unicodedata.normalize('NFKD', text)
        return ''.join(ch for ch in normalized if not unicodedata.combining(ch))

    @classmethod
    def _normalize_header(cls, raw_header: Any) -> str:
        if raw_header is None:
            return ''
        cleaned = cls._strip_accents(str(raw_header).strip().lower())
        for sep in (' ', '-', '.', '/'):
            cleaned = cleaned.replace(sep, '_')
        while '__' in cleaned:
            cleaned = cleaned.replace('__', '_')
        cleaned = cleaned.strip('_')
        return cls.HEADER_ALIASES.get(cleaned, cleaned)

    @classmethod
    def _normalize_category(cls, raw_category: Any) -> str | None:
        if raw_category is None:
            return None
        cleaned = cls._strip_accents(str(raw_category).strip().lower())
        if cleaned in ('estudiantes', 'estudiante', 'estudiantes por equipos', 'estudiantil'):
            return 'estudiantes'
        if cleaned in ('interfacultades', 'interfacultad', 'interfacultades por equipos', 'docentes'):
            return 'interfacultades'
        return None

    @staticmethod
    def generate_secure_password(length: int = 12) -> str:
        chars = string.ascii_letters + string.digits + '!@#$%&*'
        return get_random_string(length, chars)

    @classmethod
    def parse_file(cls, file_bytes: bytes, filename: str) -> Tuple[List[Dict[str, Any]], List[str]]:
        """
        Lee un archivo .xlsx o .csv y retorna (filas_normalizadas, errores).
        Cada fila incluye '_fila' con el número de línea real en el archivo (base 1).
        """
        lower_name = (filename or '').lower().strip()
        if lower_name.endswith('.xlsx'):
            return cls._parse_xlsx(file_bytes)
        if lower_name.endswith('.csv'):
            return cls._parse_csv(file_bytes)
        return [], [
            "Formato de archivo no soportado. Sube un archivo Excel (.xlsx) o CSV (.csv)."
        ]

    @classmethod
    def _parse_xlsx(cls, file_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[str]]:
        import openpyxl

        try:
            wb = openpyxl.load_workbook(
                io.BytesIO(file_bytes),
                read_only=True,
                data_only=True,
            )
        except Exception as exc:
            return [], [f"No se pudo abrir el archivo Excel (.xlsx): {exc}"]

        try:
            ws = wb.active
            raw_rows = list(ws.iter_rows(values_only=True))
        finally:
            wb.close()

        if not raw_rows:
            return [], ["El archivo Excel está vacío."]

        return cls._extract_rows_from_matrix(raw_rows)

    @classmethod
    def _parse_csv(cls, file_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[str]]:
        text = None
        for encoding in ('utf-8-sig', 'utf-8', 'latin-1'):
            try:
                text = file_bytes.decode(encoding)
                break
            except UnicodeDecodeError:
                continue

        if text is None:
            return [], ["No se pudo decodificar el archivo CSV (usa UTF-8 o Latin-1)."]

        sample = text[:4096]
        delimiter = ','
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
            delimiter = dialect.delimiter
        except csv.Error:
            first_line = sample.splitlines()[0] if sample.splitlines() else ''
            if first_line.count(';') > first_line.count(','):
                delimiter = ';'

        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        raw_rows = [tuple(row) for row in reader]
        if not raw_rows:
            return [], ["El archivo CSV está vacío."]

        return cls._extract_rows_from_matrix(raw_rows)

    @classmethod
    def _extract_rows_from_matrix(
        cls,
        raw_rows: List[Tuple[Any, ...]],
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        header_idx = None
        headers: List[str] = []

        for idx, row in enumerate(raw_rows):
            if row and any(cell is not None and str(cell).strip() != '' for cell in row):
                header_idx = idx
                headers = [cls._normalize_header(cell) for cell in row]
                break

        if header_idx is None:
            return [], ["El archivo no contiene encabezados ni datos."]

        missing = [col for col in cls.REQUIRED_COLUMNS if col not in headers]
        if missing:
            return [], [
                f"Faltan columnas obligatorias en el encabezado: {', '.join(missing)}. "
                f"Columnas requeridas: {', '.join(cls.REQUIRED_COLUMNS)}."
            ]

        parsed_rows: List[Dict[str, Any]] = []
        for offset, row in enumerate(raw_rows[header_idx + 1:], start=header_idx + 2):
            if not row or all(cell is None or str(cell).strip() == '' for cell in row):
                continue

            row_dict: Dict[str, Any] = {'_fila': offset}
            for col_idx, col_name in enumerate(headers):
                if not col_name:
                    continue
                val = row[col_idx] if col_idx < len(row) else None
                row_dict[col_name] = val
            parsed_rows.append(row_dict)

        if not parsed_rows:
            return [], ["El archivo tiene encabezados pero no contiene filas de equipos."]

        return parsed_rows, []

    @classmethod
    def validar_y_normalizar_filas(
        cls,
        raw_rows: List[Dict[str, Any]],
        modo_produccion: bool = True,
    ) -> Tuple[List[Dict[str, Any]], List[str]]:
        """Valida todas las filas y prepara las estructuras listas para insertar."""
        errores: List[str] = []
        dorsales_vistos: Dict[int, int] = {}
        credenciales_por_usuario: Dict[str, str] = {}
        filas_limpias: List[Dict[str, Any]] = []

        for row in raw_rows:
            fila_num = row.get('_fila', '?')

            # 1. Dorsal
            raw_dorsal = row.get('dorsal')
            dorsal = None
            if raw_dorsal is None or str(raw_dorsal).strip() == '':
                errores.append(f"Fila {fila_num}: El campo 'dorsal' es obligatorio.")
            else:
                try:
                    if isinstance(raw_dorsal, float) and raw_dorsal.is_integer():
                        dorsal = int(raw_dorsal)
                    else:
                        dorsal_str = str(raw_dorsal).strip()
                        if dorsal_str.endswith('.0'):
                            dorsal_str = dorsal_str[:-2]
                        dorsal = int(dorsal_str)
                    if dorsal <= 0:
                        errores.append(f"Fila {fila_num}: El dorsal '{raw_dorsal}' debe ser mayor a 0.")
                        dorsal = None
                except (ValueError, TypeError):
                    errores.append(f"Fila {fila_num}: El dorsal '{raw_dorsal}' no es un número entero válido.")

            if dorsal is not None:
                if dorsal in dorsales_vistos:
                    errores.append(
                        f"Fila {fila_num}: El dorsal {dorsal} está duplicado en el archivo "
                        f"(ya apareció en la fila {dorsales_vistos[dorsal]})."
                    )
                else:
                    dorsales_vistos[dorsal] = fila_num

            # 2. Equipo
            equipo_nombre = str(row.get('equipo') or '').strip()
            if not equipo_nombre:
                errores.append(f"Fila {fila_num}: El nombre del 'equipo' es obligatorio.")
            elif len(equipo_nombre) > 200:
                errores.append(f"Fila {fila_num}: El nombre del equipo excede 200 caracteres.")

            # 3. Categoría
            raw_cat = row.get('categoria')
            categoria = cls._normalize_category(raw_cat)
            if not categoria:
                errores.append(
                    f"Fila {fila_num}: Categoría '{raw_cat}' inválida. "
                    f"Usa 'estudiantes' o 'interfacultades'."
                )

            # 4. Nombre y apellido del juez
            raw_nombre = str(row.get('juez_nombre') or '').strip()
            raw_apellido = str(row.get('juez_apellido') or '').strip()
            if not raw_nombre:
                errores.append(f"Fila {fila_num}: El campo 'juez_nombre' es obligatorio.")
                first_name, last_name = '', ''
            elif raw_apellido:
                first_name, last_name = raw_nombre, raw_apellido
            else:
                parts = raw_nombre.split(None, 1)
                first_name = parts[0]
                last_name = parts[1] if len(parts) > 1 else ''

            # 5. Usuario del juez
            raw_username = str(row.get('juez_usuario') or '').strip()
            if raw_username:
                username = raw_username
            elif dorsal is not None:
                username = f"juez{dorsal}"
            else:
                username = ''

            if username and ' ' in username:
                errores.append(
                    f"Fila {fila_num}: El usuario '{username}' no puede contener espacios."
                )

            # 6. Contraseña del juez (si un mismo juez tiene varios equipos, conserva la misma clave)
            raw_password = str(row.get('juez_password') or '').strip()
            if username in credenciales_por_usuario:
                password = credenciales_por_usuario[username]
            elif raw_password:
                password = raw_password
                if username:
                    credenciales_por_usuario[username] = password
            else:
                if modo_produccion:
                    password = cls.generate_secure_password(12)
                else:
                    suffix = dorsal if dorsal is not None else fila_num
                    password = f"juez{suffix}123"
                if username:
                    credenciales_por_usuario[username] = password

            # 7. Email
            raw_email = str(row.get('juez_email') or '').strip()
            email = raw_email if raw_email else (f"{username}@5k.local" if username else '')

            filas_limpias.append({
                'fila': fila_num,
                'dorsal': dorsal,
                'equipo': equipo_nombre,
                'categoria': categoria,
                'first_name': first_name,
                'last_name': last_name,
                'username': username,
                'password': password,
                'email': email,
            })

        return filas_limpias, errores

    @staticmethod
    def limpiar_base() -> Dict[str, int]:
        """
        Borra TODAS las competencias, equipos, jueces y registros de tiempo.
        No toca los usuarios administradores de Django. Debe llamarse dentro de una
        transacción junto con la importación, para que un error no deje la base vacía.
        """
        from app.models import Competencia, Equipo, Juez, RegistroTiempo

        return {
            'registros de tiempo': RegistroTiempo.objects.all().delete()[0],
            'equipos': Equipo.objects.all().delete()[0],
            'jueces': Juez.objects.all().delete()[0],
            'competencias': Competencia.objects.all().delete()[0],
        }

    @classmethod
    def importar_en_competencia(
        cls,
        competencia,
        file_bytes: bytes,
        filename: str,
        modo_produccion: bool = True,
        reemplazar_equipos: bool = False,
        activar_exclusiva: bool = False,
    ) -> Dict[str, Any]:
        """
        Valida e importa jueces y equipos dentro de una competencia en una sola transacción.
        """
        from app.models import Competencia, Equipo, Juez, RegistroTiempo

        if competencia.is_running:
            return {
                'exito': False,
                'errores': [
                    f"La competencia '{competencia.name}' está actualmente EN CURSO. "
                    f"Detén la competencia antes de modificar sus equipos."
                ],
            }

        raw_rows, parse_errors = cls.parse_file(file_bytes, filename)
        if parse_errors:
            return {'exito': False, 'errores': parse_errors}

        filas, val_errors = cls.validar_y_normalizar_filas(
            raw_rows,
            modo_produccion=modo_produccion,
        )
        if val_errors:
            return {'exito': False, 'errores': val_errors}

        with transaction.atomic():
            if reemplazar_equipos:
                tiene_registros = RegistroTiempo.objects.filter(
                    team__competition=competencia
                ).exists()
                if tiene_registros:
                    return {
                        'exito': False,
                        'errores': [
                            f"La competencia '{competencia.name}' ya tiene registros de tiempo guardados. "
                            f"Por seguridad no se pueden reemplazar sus equipos automáticamente."
                        ],
                    }
                Equipo.objects.filter(competition=competencia).delete()
            else:
                dorsales_archivo = [f['dorsal'] for f in filas]
                existentes = list(
                    Equipo.objects.filter(
                        competition=competencia,
                        number__in=dorsales_archivo,
                    ).values_list('number', flat=True)
                )
                if existentes:
                    lista_dorsales = ', '.join(str(d) for d in sorted(existentes))
                    return {
                        'exito': False,
                        'errores': [
                            f"La competencia '{competencia.name}' ya tiene equipos con los dorsales: "
                            f"{lista_dorsales}. Marca la opción 'Reemplazar equipos existentes' o corrige el archivo."
                        ],
                    }

            if activar_exclusiva:
                Competencia.objects.exclude(pk=competencia.pk).filter(
                    is_running=False
                ).update(is_active=False)
                if not competencia.is_active:
                    competencia.is_active = True
                    competencia.save(update_fields=['is_active'])

            jueces_nuevos = 0
            jueces_actualizados = 0
            jueces_procesados: Dict[str, Any] = {}
            credenciales: List[Dict[str, Any]] = []

            for item in sorted(filas, key=lambda x: x['dorsal']):
                username = item['username']
                if username in jueces_procesados:
                    juez = jueces_procesados[username]
                else:
                    juez = Juez.objects.filter(username__iexact=username).first()
                    if juez is None:
                        juez = Juez(
                            username=username,
                            first_name=item['first_name'],
                            last_name=item['last_name'],
                            email=item['email'],
                            is_active=True,
                        )
                        juez.set_password(item['password'])
                        juez.save()
                        jueces_nuevos += 1
                    else:
                        juez.first_name = item['first_name']
                        juez.last_name = item['last_name']
                        juez.email = item['email']
                        juez.is_active = True
                        juez.set_password(item['password'])
                        juez.save()
                        jueces_actualizados += 1
                    jueces_procesados[username] = juez

                Equipo.objects.create(
                    name=item['equipo'],
                    number=item['dorsal'],
                    category=item['categoria'],
                    competition=competencia,
                    judge=juez,
                )

                credenciales.append({
                    'dorsal': item['dorsal'],
                    'equipo': item['equipo'],
                    'categoria': item['categoria'],
                    'juez_nombre': f"{item['first_name']} {item['last_name']}".strip(),
                    'username': juez.username,
                    'password': item['password'],
                    'email': item['email'],
                })

        return {
            'exito': True,
            'competencia_id': competencia.pk,
            'competencia_nombre': competencia.name,
            'modo_produccion': modo_produccion,
            'generado_en': timezone.localtime().strftime('%d/%m/%Y %H:%M:%S'),
            'total_equipos': len(credenciales),
            'total_interfacultades': sum(1 for c in credenciales if c['categoria'] == 'interfacultades'),
            'total_estudiantes': sum(1 for c in credenciales if c['categoria'] == 'estudiantes'),
            'jueces_nuevos': jueces_nuevos,
            'jueces_actualizados': jueces_actualizados,
            'credenciales': credenciales,
        }

    @classmethod
    def generar_plantilla_xlsx(cls) -> bytes:
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Equipos y Jueces'

        header_fill = PatternFill(start_color='1E3A8A', end_color='1E3A8A', fill_type='solid')
        header_font = Font(color='FFFFFF', bold=True)

        ws.append(cls.TEMPLATE_COLUMNS)
        for col_idx in range(1, len(cls.TEMPLATE_COLUMNS) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        for sample_row in cls.TEMPLATE_EXAMPLES:
            ws.append(sample_row)

        widths = [10, 32, 18, 20, 20, 16, 18, 24]
        for idx, width in enumerate(widths, start=1):
            col_letter = openpyxl.utils.get_column_letter(idx)
            ws.column_dimensions[col_letter].width = width

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    @classmethod
    def generar_plantilla_csv(cls) -> bytes:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(cls.TEMPLATE_COLUMNS)
        for sample_row in cls.TEMPLATE_EXAMPLES:
            writer.writerow(sample_row)
        return ('\ufeff' + output.getvalue()).encode('utf-8')

    @classmethod
    def generar_credenciales_xlsx(cls, resumen: Dict[str, Any]) -> bytes:
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Credenciales Jueces'

        title_font = Font(size=13, bold=True)
        ws['A1'] = f"CREDENCIALES DE ACCESO — {resumen['competencia_nombre']}"
        ws['A1'].font = title_font
        ws['A2'] = (
            f"Generado: {resumen['generado_en']} | "
            f"Modo: {'PRODUCCIÓN (Claves seguras)' if resumen['modo_produccion'] else 'PRUEBAS'}"
        )

        headers = ['Dorsal', 'Equipo', 'Categoría', 'Juez', 'Usuario', 'Contraseña', 'Email']
        ws.append([])
        ws.append(headers)

        header_row = 4
        header_fill = PatternFill(start_color='1E3A8A', end_color='1E3A8A', fill_type='solid')
        header_font = Font(color='FFFFFF', bold=True)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=header_row, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        cat_labels = {
            'interfacultades': 'Interfacultades',
            'estudiantes': 'Estudiantes',
        }
        for cred in resumen['credenciales']:
            ws.append([
                cred['dorsal'],
                cred['equipo'],
                cat_labels.get(cred['categoria'], cred['categoria']),
                cred['juez_nombre'],
                cred['username'],
                cred['password'],
                cred['email'],
            ])

        widths = [10, 34, 18, 28, 16, 18, 24]
        for idx, width in enumerate(widths, start=1):
            col_letter = openpyxl.utils.get_column_letter(idx)
            ws.column_dimensions[col_letter].width = width

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    @classmethod
    def generar_credenciales_txt(cls, resumen: Dict[str, Any]) -> str:
        lines: List[str] = []
        lines.append('═' * 70)
        lines.append(f"  CREDENCIALES DE ACCESO — {resumen['competencia_nombre']}")
        lines.append('═' * 70)
        lines.append(f"Generado: {resumen['generado_en']}")
        lines.append(
            f"Modo: {'PRODUCCIÓN (Contraseñas seguras)' if resumen['modo_produccion'] else 'PRUEBAS'}"
        )
        lines.append(f"Total equipos: {resumen['total_equipos']}")
        lines.append('═' * 70)
        lines.append('')

        grupos = [
            ('INTERFACULTADES POR EQUIPOS', 'interfacultades'),
            ('ESTUDIANTES POR EQUIPOS', 'estudiantes'),
        ]
        for titulo, cat_key in grupos:
            items = [c for c in resumen['credenciales'] if c['categoria'] == cat_key]
            if not items:
                continue
            lines.append('┌' + '─' * 68 + '┐')
            lines.append('│' + f" {titulo} ({len(items)} equipos)".center(68) + '│')
            lines.append('└' + '─' * 68 + '┘')
            lines.append('')
            for cred in items:
                lines.append(f"DORSAL #{cred['dorsal']:02d} — {cred['equipo']}")
                lines.append(f"  Juez:       {cred['juez_nombre']}")
                lines.append(f"  Usuario:    {cred['username']}")
                lines.append(f"  Contraseña: {cred['password']}")
                lines.append('─' * 70)
            lines.append('')

        return '\n'.join(lines)
