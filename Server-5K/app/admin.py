from django.contrib import admin
from django import forms
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.text import slugify
from django.urls import path, reverse
from django.shortcuts import redirect, render
from django.contrib import messages
from app.models import Competencia, Juez, Equipo, RegistroTiempo, ResultadoEquipo
from app.services.importacion_service import ImportacionService

# ======= FILTROS PERSONALIZADOS =======

class EstadoCompetenciaFilter(admin.SimpleListFilter):
    title = 'Estado de la Competencia'
    parameter_name = 'estado'

    def lookups(self, request, model_admin):
        return (
            ('en_curso', 'En curso'),
            ('finalizada', 'Finalizada'),
            ('programada', 'Programada'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'en_curso':
            return queryset.filter(is_running=True)
        if self.value() == 'finalizada':
            return queryset.filter(is_running=False, finished_at__isnull=False)
        if self.value() == 'programada':
            return queryset.filter(is_running=False, finished_at__isnull=True)
        return queryset

# ======= FORMULARIO DE IMPORTACIÓN EXCEL / CSV =======

class ImportarEquiposAdminForm(forms.Form):
    competencia = forms.ModelChoiceField(
        queryset=Competencia.objects.filter(is_running=False).order_by('-datetime'),
        required=False,
        label="Competencia existente",
        empty_label="— O crea una nueva competencia abajo —",
        help_text="Selecciona una competencia existente (que no esté en curso) o deja vacío para crear una nueva.",
    )
    nueva_competencia_nombre = forms.CharField(
        required=False,
        max_length=200,
        label="Nombre de nueva competencia",
        widget=forms.TextInput(attrs={'placeholder': 'Ej: UNL 5K ACTIVATE 2026', 'style': 'width: 320px;'}),
    )
    nueva_competencia_fecha = forms.DateTimeField(
        required=False,
        label="Fecha y hora de la nueva competencia",
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )
    archivo = forms.FileField(
        label="Archivo Excel (.xlsx) o CSV (.csv)",
        help_text="Columnas obligatorias: dorsal, equipo, categoria, juez_nombre. Opcionales: juez_apellido, juez_usuario, juez_password, juez_email.",
    )
    modo_produccion = forms.ChoiceField(
        choices=[
            ('prod', 'Producción — Contraseñas aleatorias seguras de 12 caracteres (Recomendado)'),
            ('dev', 'Pruebas / Ensayo — Contraseñas simples (juez1123, juez2123...)'),
        ],
        initial='prod',
        label="Generación de contraseñas",
        help_text="Se aplica a las filas cuya columna juez_password esté vacía.",
    )
    reemplazar_equipos = forms.BooleanField(
        required=False,
        initial=False,
        label="Reemplazar equipos previos de esta competencia",
        help_text="Elimina los equipos actuales de la competencia seleccionada antes de importar (bloqueado si ya existen tiempos registrados).",
    )
    activar_exclusiva = forms.BooleanField(
        required=False,
        initial=True,
        label="Dejar esta competencia como la única activa",
        help_text="Marca esta competencia como activa y desactiva las competencias de años anteriores (conservando sus resultados históricos).",
    )
    limpiar_todo = forms.BooleanField(
        required=False,
        initial=False,
        label="Borrar TODA la base antes de importar",
        help_text=(
            "<strong style='color:#b91c1c;'>Elimina todas las competencias, equipos, jueces y tiempos registrados</strong>, "
            "incluso de competencias anteriores. No borra a los administradores. "
            "Si eliges una competencia existente, se vuelve a crear con el mismo nombre y fecha. "
            "Si el archivo tiene errores, no se borra nada."
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        competencia = cleaned_data.get('competencia')
        nuevo_nombre = (cleaned_data.get('nueva_competencia_nombre') or '').strip()
        nueva_fecha = cleaned_data.get('nueva_competencia_fecha')

        if not competencia and not nuevo_nombre:
            raise forms.ValidationError(
                "Selecciona una competencia existente o escribe el nombre para crear una nueva."
            )
        if competencia and nuevo_nombre:
            raise forms.ValidationError(
                "Elige solo una opción: selecciona una competencia existente O escribe el nombre de una nueva, no ambas."
            )
        if nuevo_nombre and not nueva_fecha:
            cleaned_data['nueva_competencia_fecha'] = timezone.now() + timezone.timedelta(days=7)

        archivo = cleaned_data.get('archivo')
        if archivo:
            lower_name = archivo.name.lower()
            if not (lower_name.endswith('.xlsx') or lower_name.endswith('.csv')):
                self.add_error('archivo', "Solo se aceptan archivos .xlsx o .csv.")

        return cleaned_data


# ======= INLINES =======

class EquipoInline(admin.TabularInline):
    model = Equipo
    extra = 0
    fields = ['number', 'name', 'category', 'judge', 'num_registros_display']
    readonly_fields = ['num_registros_display']

    def num_registros_display(self, obj):
        if obj.pk:
            count = obj.times.count()
            return format_html('<b>{}</b> registros', count)
        return '-'
    num_registros_display.short_description = 'Registros'

class RegistroTiempoInline(admin.TabularInline):
    model = RegistroTiempo
    extra = 0
    fields = ['tiempo_formateado_display', 'created_at']
    readonly_fields = ['tiempo_formateado_display', 'created_at']
    can_delete = True
    ordering = ['time']

    def tiempo_formateado_display(self, obj):
        if obj.pk:
            return format_html(
                '<b>{}h {}m {}s {}ms</b>',
                obj.hours, obj.minutes, obj.seconds, obj.milliseconds
            )
        return '-'
    tiempo_formateado_display.short_description = 'Tiempo'

# ======= ADMIN MODELS =======

@admin.register(Competencia)
class CompetenciaAdmin(admin.ModelAdmin):
    list_display = [
        'name',
        'datetime',
        'get_status_display',
        'total_equipos',
        'total_registros',
        'is_active',
        'acciones_competencia',
    ]
    list_filter = [EstadoCompetenciaFilter, 'is_active']
    search_fields = ['name']
    readonly_fields = ['started_at', 'finished_at']
    list_per_page = 25
    actions = ['iniciar_competencia', 'detener_competencia']
    
    # Template personalizado para incluir cronómetro
    change_list_template = 'admin/app/competencia/change_list.html'

    fieldsets = (
        ('Información General', {
            'fields': ('name', 'datetime', 'is_active')
        }),
        ('Estado de la Competencia', {
            'fields': ('is_running', 'started_at', 'finished_at'),
            'classes': ('collapse',)
        }),
    )

    inlines = [EquipoInline]

    def total_equipos(self, obj):
        return obj.teams.count()
    total_equipos.short_description = 'Equipos'

    def total_registros(self, obj):
        # Suma registros de todos los equipos en esta competencia
        return RegistroTiempo.objects.filter(team__competition=obj).count()
    total_registros.short_description = 'Registros de Tiempo'

    def get_status_display(self, obj):
        """Muestra el estado con cronómetro inline si está en curso"""
        if obj.is_running:
            # Incluir cronómetro inline cuando está en curso
            started_at_iso = obj.started_at.isoformat() if obj.started_at else ''
            return format_html(
                '<div style="display: flex; align-items: center; gap: 10px;">'
                '<span style="padding: 6px 12px; background-color: #28a745; color: white; '
                'border-radius: 20px; font-weight: bold; font-size: 11px; '
                'text-transform: uppercase; letter-spacing: 0.5px;">'
                'EN CURSO</span>'
                '<span class="cronometro-inline" data-started-at="{}" '
                'style="font-family: \'Courier New\', monospace; font-size: 16px; '
                'font-weight: bold; color: #28a745; background: #f0f0f0; padding: 4px 10px; '
                'border-radius: 5px; min-width: 100px; text-align: center;">00:00:00</span>'
                '</div>',
                started_at_iso
            )
        elif obj.finished_at:
            return format_html(
                '<span style="padding: 6px 12px; background-color: #6c757d; color: white; '
                'border-radius: 20px; font-weight: bold; font-size: 11px; '
                'text-transform: uppercase; letter-spacing: 0.5px;">'
                '{}</span>',
                'FINALIZADA'
            )
        else:
            return format_html(
                '<span style="padding: 6px 12px; background-color: #ffc107; color: #000; '
                'border-radius: 20px; font-weight: bold; font-size: 11px; '
                'text-transform: uppercase; letter-spacing: 0.5px;">'
                '{}</span>',
                'PROGRAMADA'
            )
    
    get_status_display.short_description = 'Estado'

    def acciones_competencia(self, obj):
        """Muestra botones de acción para iniciar/detener la competencia"""
        from django.urls import reverse
        from django.utils.html import format_html
        
        if obj.is_running:
            # Botón para detener (rojo)
            url = reverse('admin:app_competencia_detener', args=[obj.pk])
            return format_html(
                '<a class="button" href="{}" onclick="return confirm(\'¿Estás seguro de detener esta competencia?\');" '
                'style="background-color: #dc3545; color: white; padding: 6px 12px; '
                'text-decoration: none; border-radius: 4px; font-size: 12px; font-weight: bold; '
                'display: inline-block; border: none; cursor: pointer;">'
                'Detener</a>',
                url
            )
        else:
            # Botones para iniciar (verde) e importar Excel/CSV (azul)
            import json

            iniciar_url = reverse('admin:app_competencia_iniciar', args=[obj.pk])
            importar_url = f"{reverse('admin:app_competencia_importar')}?competencia={obj.pk}"
            confirm_message = f"¿Iniciar la competencia {json.dumps(obj.name)}?"
            
            return format_html(
                '<div style="display: flex; gap: 6px; flex-wrap: wrap;">'
                '<a class="button" href="{}" onclick="return confirm({});" '
                'style="background-color: #28a745; color: white; padding: 6px 12px; '
                'text-decoration: none; border-radius: 4px; font-size: 12px; font-weight: bold; '
                'display: inline-block; border: none; cursor: pointer;">'
                'Iniciar</a>'
                '<a class="button" href="{}" '
                'style="background-color: #1e3a8a; color: white; padding: 6px 10px; '
                'text-decoration: none; border-radius: 4px; font-size: 12px; font-weight: bold; '
                'display: inline-block; border: none; cursor: pointer;">'
                'Importar Excel/CSV</a>'
                '</div>',
                iniciar_url, confirm_message, importar_url
            )
    
    acciones_competencia.short_description = 'Acciones'
    acciones_competencia.allow_tags = True

    def iniciar_competencia(self, request, queryset):
        """Acción personalizada para iniciar competencia (solo una a la vez)"""
        if queryset.count() > 1:
            self.message_user(request, "Solo puedes iniciar una competencia a la vez.", level='error')
            return
        
        competencia = queryset.first()
        resultado = competencia.start()
        
        if resultado['success']:
            self.message_user(request, f"Competencia '{competencia.name}' iniciada correctamente.")
        elif resultado['message'] == 'already_running':
            self.message_user(
                request, 
                f"La competencia '{competencia.name}' ya está en curso.", 
                level='warning'
            )
        elif resultado['message'] == 'another_running':
            otra = resultado['competencia']
            self.message_user(
                request,
                f"No se puede iniciar '{competencia.name}'. La competencia '{otra.name}' ya está en curso. "
                f"Primero debes detener la competencia activa desde el administrador.",
                level='error'
            )
    
    iniciar_competencia.short_description = "Iniciar competencia seleccionada"

    def detener_competencia(self, request, queryset):
        """Acción personalizada para detener competencia"""
        count = 0
        for competencia in queryset:
            resultado = competencia.stop()
            if resultado['success']:
                count += 1
        
        if count > 0:
            self.message_user(request, f"{count} competencia(s) detenida(s) correctamente.")
        else:
            self.message_user(request, "Las competencias seleccionadas no estaban en curso.", level='warning')
    
    detener_competencia.short_description = "Detener competencia(s) seleccionada(s)"

    def get_urls(self):
        """Agrega URLs personalizadas para iniciar/detener e importar Excel/CSV"""
        urls = super().get_urls()
        custom_urls = [
            path(
                'importar/',
                self.admin_site.admin_view(self.importar_equipos_view),
                name='app_competencia_importar',
            ),
            path(
                'importar/resultado/',
                self.admin_site.admin_view(self.importar_resultado_view),
                name='app_competencia_importar_resultado',
            ),
            path(
                'importar/plantilla/<str:formato>/',
                self.admin_site.admin_view(self.descargar_plantilla_view),
                name='app_competencia_importar_plantilla',
            ),
            path(
                'importar/credenciales/<str:formato>/',
                self.admin_site.admin_view(self.descargar_credenciales_view),
                name='app_competencia_importar_credenciales',
            ),
            path(
                '<int:competencia_id>/iniciar/',
                self.admin_site.admin_view(self.iniciar_competencia_view),
                name='app_competencia_iniciar',
            ),
            path(
                '<int:competencia_id>/detener/',
                self.admin_site.admin_view(self.detener_competencia_view),
                name='app_competencia_detener',
            ),
        ]
        return custom_urls + urls

    SESSION_IMPORT_KEY = 'ultima_importacion_credenciales'

    def importar_equipos_view(self, request):
        """Vista en Django Admin para subir Excel (.xlsx) o CSV (.csv) de jueces y equipos."""
        errores_archivo = []
        initial = {}
        comp_param = request.GET.get('competencia')
        if comp_param and comp_param.isdigit():
            initial['competencia'] = int(comp_param)

        if request.method == 'POST':
            form = ImportarEquiposAdminForm(request.POST, request.FILES)
            if form.is_valid():
                archivo = form.cleaned_data['archivo']
                file_bytes = archivo.read()
                modo_prod = form.cleaned_data['modo_produccion'] == 'prod'
                reemplazar = form.cleaned_data['reemplazar_equipos']
                activar_exclusiva = form.cleaned_data['activar_exclusiva']
                limpiar_todo = form.cleaned_data['limpiar_todo']

                try:
                    with transaction.atomic():
                        competencia = form.cleaned_data['competencia']
                        if limpiar_todo:
                            # Si eligió una competencia existente, se recrea con su nombre y fecha.
                            if competencia is not None:
                                nombre, fecha = competencia.name, competencia.datetime
                            else:
                                nombre = form.cleaned_data['nueva_competencia_nombre'].strip()
                                fecha = form.cleaned_data['nueva_competencia_fecha']
                            ImportacionService.limpiar_base()
                            competencia = Competencia.objects.create(
                                name=nombre,
                                datetime=fecha,
                                is_active=True,
                                is_running=False,
                            )
                        elif competencia is None:
                            competencia = Competencia.objects.create(
                                name=form.cleaned_data['nueva_competencia_nombre'].strip(),
                                datetime=form.cleaned_data['nueva_competencia_fecha'],
                                is_active=True,
                                is_running=False,
                            )

                        resultado = ImportacionService.importar_en_competencia(
                            competencia=competencia,
                            file_bytes=file_bytes,
                            filename=archivo.name,
                            modo_produccion=modo_prod,
                            reemplazar_equipos=reemplazar,
                            activar_exclusiva=activar_exclusiva,
                        )
                        if not resultado['exito']:
                            errores_archivo = resultado['errores']
                            transaction.set_rollback(True)
                        else:
                            request.session[self.SESSION_IMPORT_KEY] = resultado
                            messages.success(
                                request,
                                f"Se importaron {resultado['total_equipos']} equipos en "
                                f"'{resultado['competencia_nombre']}'. Descarga las credenciales abajo.",
                            )
                            return redirect('admin:app_competencia_importar_resultado')
                except Exception as exc:
                    errores_archivo = [f"Error inesperado durante la importación: {exc}"]
        else:
            form = ImportarEquiposAdminForm(initial=initial)

        context = {
            **self.admin_site.each_context(request),
            'opts': self.model._meta,
            'title': 'Importar Equipos y Jueces (Excel / CSV)',
            'form': form,
            'errores_archivo': errores_archivo,
        }
        return render(request, 'admin/app/competencia/importar_equipos.html', context)

    def importar_resultado_view(self, request):
        """Muestra resumen de importación y botones para descargar credenciales."""
        resumen = request.session.get(self.SESSION_IMPORT_KEY)
        if not resumen:
            messages.warning(request, "No hay una importación reciente en la sesión actual.")
            return redirect('admin:app_competencia_importar')

        context = {
            **self.admin_site.each_context(request),
            'opts': self.model._meta,
            'title': f"Credenciales Generadas — {resumen['competencia_nombre']}",
            'resumen': resumen,
        }
        return render(request, 'admin/app/competencia/importar_resultado.html', context)

    def descargar_plantilla_view(self, request, formato):
        """Descarga plantilla de ejemplo en .xlsx o .csv."""
        formato = formato.lower()
        if formato == 'xlsx':
            contenido = ImportacionService.generar_plantilla_xlsx()
            response = HttpResponse(
                contenido,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            )
            response['Content-Disposition'] = 'attachment; filename="plantilla_equipos_jueces_5k.xlsx"'
            return response
        if formato == 'csv':
            contenido = ImportacionService.generar_plantilla_csv()
            response = HttpResponse(contenido, content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = 'attachment; filename="plantilla_equipos_jueces_5k.csv"'
            return response
        messages.error(request, "Formato de plantilla no válido.")
        return redirect('admin:app_competencia_importar')

    def descargar_credenciales_view(self, request, formato):
        """Descarga las credenciales de la última importación en .xlsx o .txt."""
        resumen = request.session.get(self.SESSION_IMPORT_KEY)
        if not resumen:
            messages.error(request, "La sesión de credenciales expiró. Realiza la importación nuevamente.")
            return redirect('admin:app_competencia_importar')

        slug = slugify(resumen['competencia_nombre']) or 'competencia_5k'
        formato = formato.lower()
        if formato == 'xlsx':
            contenido = ImportacionService.generar_credenciales_xlsx(resumen)
            response = HttpResponse(
                contenido,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            )
            response['Content-Disposition'] = f'attachment; filename="credenciales_{slug}.xlsx"'
            return response
        if formato == 'txt':
            contenido = ImportacionService.generar_credenciales_txt(resumen)
            response = HttpResponse(contenido, content_type='text/plain; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="credenciales_{slug}.txt"'
            return response

        messages.error(request, "Formato de descarga no soportado.")
        return redirect('admin:app_competencia_importar_resultado')

    def iniciar_competencia_view(self, request, competencia_id):
        """Vista para iniciar una competencia desde el botón"""
        try:
            competencia = Competencia.objects.get(pk=competencia_id)
            resultado = competencia.start()
            
            if resultado['success']:
                messages.success(request, f"Competencia '{competencia.name}' iniciada correctamente.")
            elif resultado['message'] == 'already_running':
                messages.warning(request, f"La competencia '{competencia.name}' ya está en curso.")
            elif resultado['message'] == 'another_running':
                otra = resultado['competencia']
                messages.error(
                    request,
                    f"No se puede iniciar '{competencia.name}'. La competencia '{otra.name}' ya está en curso. "
                    f"Primero debes detener la competencia activa."
                )
        except Competencia.DoesNotExist:
            messages.error(request, "La competencia no existe.")
        
        return redirect('admin:app_competencia_changelist')

    def detener_competencia_view(self, request, competencia_id):
        """Vista para detener una competencia desde el botón"""
        try:
            competencia = Competencia.objects.get(pk=competencia_id)
            resultado = competencia.stop()
            
            if resultado['success']:
                messages.success(request, f"Competencia '{competencia.name}' detenida correctamente.")
            else:
                messages.warning(request, f"La competencia '{competencia.name}' no estaba en curso.")
        except Competencia.DoesNotExist:
            messages.error(request, "La competencia no existe.")
        
        return redirect('admin:app_competencia_changelist')


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ['number', 'name', 'category', 'competition', 'judge', 'num_registros', 'ver_resultados']
    list_filter = ['competition', 'category', 'judge']
    search_fields = ['name', 'number']
    inlines = [RegistroTiempoInline]
    list_select_related = ['competition', 'judge']

    def num_registros(self, obj):
        return obj.times.count()
    num_registros.short_description = 'Registros'

    def ver_resultados(self, obj):
        from django.urls import reverse
        from django.utils.html import format_html
        url = reverse('admin:app_resultadoequipo_change', args=[obj.pk])
        return format_html('<a href="{}" class="button">Ver Resultados</a>', url)
    ver_resultados.short_description = 'Resultados'
    ver_resultados.allow_tags = True


class JuezAdminForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Contraseña',
        required=False,
        widget=forms.PasswordInput,
        help_text='Se guarda de forma segura (hash). En edición, déjalo vacío si no deseas cambiarla.',
    )
    password2 = forms.CharField(
        label='Confirmar contraseña',
        required=False,
        widget=forms.PasswordInput,
    )

    class Meta:
        model = Juez
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get('password1')
        password2 = cleaned.get('password2')

        if not self.instance.pk:
            # Creación: contraseña obligatoria
            if not password1:
                self.add_error('password1', 'La contraseña es obligatoria al crear un juez.')
            if not password2:
                self.add_error('password2', 'Confirma la contraseña.')

        # Si se ingresó una contraseña, deben coincidir
        if password1 or password2:
            if password1 != password2:
                self.add_error('password2', 'Las contraseñas no coinciden.')

        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        password1 = self.cleaned_data.get('password1')
        if password1:
            obj.set_password(password1)
        elif not obj.password:
            # Seguridad: nunca dejar un juez sin password
            obj.set_password('changeme')

        if commit:
            obj.save()
        return obj


@admin.register(Juez)
class JuezAdmin(admin.ModelAdmin):
    form = JuezAdminForm
    list_display = ['username', 'get_full_name', 'email', 'equipos_asignados', 'is_active']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    readonly_fields = ['created_at']

    fieldsets = (
        ('Acceso', {
            'fields': ('username', 'password1', 'password2', 'is_active')
        }),
        ('Datos', {
            'fields': ('first_name', 'last_name', 'email', 'created_at')
        }),
    )

    def equipos_asignados(self, obj):
        equipos = obj.teams.all()
        if equipos:
            return ', '.join([str(e.number) for e in equipos])
        return '-'
    equipos_asignados.short_description = 'Equipos'


@admin.register(RegistroTiempo)
class RegistroTiempoAdmin(admin.ModelAdmin):
    list_display = [
        'id_registro_corto', 
        'equipo_con_dorsal', 
        'competencia_display',
        'tiempo_formateado_display', 
        'created_at'
    ]
    list_filter = ['team__competition']
    search_fields = ['team__name']
    ordering = ['time']
    readonly_fields = ['record_id', 'team', 'time', 'hours', 'minutes', 'seconds', 'milliseconds', 'created_at']

    def id_registro_corto(self, obj):
        return str(obj.record_id)[:8]
    id_registro_corto.short_description = 'ID'

    def equipo_con_dorsal(self, obj):
        return f"{obj.team.number} {obj.team.name}"
    equipo_con_dorsal.short_description = 'Equipo'
    equipo_con_dorsal.admin_order_field = 'team__number'

    def competencia_display(self, obj):
        return obj.team.competition
    competencia_display.short_description = 'Competencia'
    competencia_display.admin_order_field = 'team__competition'

    def tiempo_formateado_display(self, obj):
        return f"{obj.hours}h {obj.minutes}m {obj.seconds}s {obj.milliseconds}ms"
    tiempo_formateado_display.short_description = 'Tiempo'


@admin.register(ResultadoEquipo)
class ResultadoEquipoAdmin(admin.ModelAdmin):
    list_display = ['number', 'name', 'competition', 'tiempo_total_display', 'num_registros']
    list_filter = ['competition']
    search_fields = ['name', 'number']
    inlines = [RegistroTiempoInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('times')

    def num_registros(self, obj):
        return obj.times.count()
    num_registros.short_description = 'Nº Registros'
    
    def tiempo_total_display(self, obj):
        total = obj.total_time()
        if total:
            hours = total // 3600000
            minutes = (total % 3600000) // 60000
            seconds = (total % 60000) // 1000
            milliseconds = total % 1000
            return f"{hours}h {minutes}m {seconds}s {milliseconds}ms"
        return '-'
    tiempo_total_display.short_description = 'Tiempo Total'
