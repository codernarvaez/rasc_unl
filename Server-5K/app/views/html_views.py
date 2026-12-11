"""
Módulo: html_views
Vistas HTML para la interfaz web pública de resultados (estilo Actívate UNL).
"""

from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from app.models import Competencia, Equipo, RegistroTiempo
from app.models.equipo import CATEGORIA_CHOICES


MEDAL_META = (
    {'place': 1, 'medal_name': 'Oro', 'tone': 'gold', 'pos_label': '1.º'},
    {'place': 2, 'medal_name': 'Plata', 'tone': 'silver', 'pos_label': '2.º'},
    {'place': 3, 'medal_name': 'Bronce', 'tone': 'bronze', 'pos_label': '3.º'},
)


def _formatear_hms(ms: int) -> str:
    """Formatea milisegundos en HH:MM:SS."""
    if not ms or ms <= 0:
        return "00:00:00"
    total_seconds = ms // 1000
    s = total_seconds % 60
    total_minutes = total_seconds // 60
    m = total_minutes % 60
    h = total_minutes // 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def _formatear_diferencia(delta_ms: int) -> str:
    """Formatea una diferencia positiva respecto al líder en +HH:MM:SS."""
    if not delta_ms or delta_ms <= 0:
        return "—"
    return f"+{_formatear_hms(delta_ms)}"


def _procesar_equipos(equipos_queryset):
    """
    Procesa los equipos con tiempos registrados: calcula totales, promedios,
    mejor marca individual, posiciones, diferencias contra el líder y podio de 3 lugares.
    """
    equipos_calificados = []
    equipos_descalificados = []
    mejor_global_ms = 0
    mejor_global_equipo = ""

    for equipo in equipos_queryset:
        tiempos_competencia = list(equipo.prefetched_tiempos)
        if not tiempos_competencia:
            continue

        tiempos_validos = [t.time for t in tiempos_competencia if t.time > 0]
        jugadores_ausentes = sum(1 for t in tiempos_competencia if t.time == 0)

        equipo.jugadores_ausentes = jugadores_ausentes
        equipo.descalificado = jugadores_ausentes > 0

        equipo.tiempo_total_ms = sum(t.time for t in tiempos_competencia)
        equipo.mejor_tiempo_ms = min(tiempos_validos) if tiempos_validos else 0
        equipo.promedio_tiempo_ms = (
            sum(tiempos_validos) // len(tiempos_validos) if tiempos_validos else 0
        )

        equipo.tiempo_total_formateado = _formatear_hms(equipo.tiempo_total_ms)
        equipo.mejor_tiempo_formateado = (
            _formatear_hms(equipo.mejor_tiempo_ms) if equipo.mejor_tiempo_ms > 0 else "—"
        )
        equipo.promedio_tiempo_formateado = (
            _formatear_hms(equipo.promedio_tiempo_ms) if equipo.promedio_tiempo_ms > 0 else "—"
        )

        equipo.num_registros = len(tiempos_competencia)
        equipo.jugadores_completados = equipo.num_registros - jugadores_ausentes

        if equipo.mejor_tiempo_ms > 0 and (
            mejor_global_ms == 0 or equipo.mejor_tiempo_ms < mejor_global_ms
        ):
            mejor_global_ms = equipo.mejor_tiempo_ms
            mejor_global_equipo = equipo.name

        if equipo.descalificado:
            equipo.posicion = None
            equipo.medal_tone = None
            equipo.medal_name = None
            equipo.diferencia_lider_ms = 0
            equipo.diferencia_lider_formateada = "—"
            equipos_descalificados.append(equipo)
        else:
            equipos_calificados.append(equipo)

    equipos_calificados.sort(
        key=lambda e: e.tiempo_total_ms if e.tiempo_total_ms > 0 else float('inf')
    )
    equipos_descalificados.sort(
        key=lambda e: (e.jugadores_ausentes, e.tiempo_total_ms)
    )

    lider_tiempo_ms = equipos_calificados[0].tiempo_total_ms if equipos_calificados else 0

    for idx, equipo in enumerate(equipos_calificados, 1):
        equipo.posicion = idx
        if idx <= 3:
            equipo.medal_tone = MEDAL_META[idx - 1]['tone']
            equipo.medal_name = MEDAL_META[idx - 1]['medal_name']
        else:
            equipo.medal_tone = None
            equipo.medal_name = None

        if idx == 1:
            equipo.diferencia_lider_ms = 0
            equipo.diferencia_lider_formateada = "—"
        else:
            delta = max(0, equipo.tiempo_total_ms - lider_tiempo_ms)
            equipo.diferencia_lider_ms = delta
            equipo.diferencia_lider_formateada = _formatear_diferencia(delta)

    # Podio en orden visual de escritorio: [2.º Plata, 1.º Oro, 3.º Bronce]
    # En móvil (.p-first { order: -1 }) se muestra 1.º -> 2.º -> 3.º
    podio_visual_order = (1, 0, 2)
    podio_slots = []
    for idx in podio_visual_order:
        meta = MEDAL_META[idx]
        eq = equipos_calificados[idx] if idx < len(equipos_calificados) else None
        podio_slots.append({
            'place': meta['place'],
            'medal_name': meta['medal_name'],
            'tone': meta['tone'],
            'pos_label': meta['pos_label'],
            'is_first': meta['place'] == 1,
            'equipo': eq,
        })

    lider = equipos_calificados[0] if equipos_calificados else None
    escoltas = []
    for idx in (1, 2):
        if idx < len(equipos_calificados):
            escoltas.append({
                'pos_label': MEDAL_META[idx]['pos_label'],
                'tone': MEDAL_META[idx]['tone'],
                'medal_name': MEDAL_META[idx]['medal_name'],
                'equipo': equipos_calificados[idx],
            })

    resumen = {
        'equipos_calificados_list': equipos_calificados,
        'equipos_descalificados_list': equipos_descalificados,
        'podio_slots': podio_slots,
        'lider': lider,
        'escoltas': escoltas,
        'mejor_marca_global_ms': mejor_global_ms,
        'mejor_marca_global_formateada': (
            _formatear_hms(mejor_global_ms) if mejor_global_ms > 0 else "—"
        ),
        'mejor_marca_equipo_nombre': mejor_global_equipo,
    }
    return resumen


def _construir_contexto_competencia(request, competencia, competencias_activas=None):
    """Construye el contexto completo de resultados para una competencia activa."""
    categoria_filtro = request.GET.get('categoria', '').strip()
    valid_cat_keys = {c[0] for c in CATEGORIA_CHOICES}
    if categoria_filtro not in valid_cat_keys:
        categoria_filtro = ''

    base_equipos_qs = Equipo.objects.filter(competition=competencia)
    if categoria_filtro:
        total_inscritos = base_equipos_qs.filter(category=categoria_filtro).count()
    else:
        total_inscritos = base_equipos_qs.count()

    tiempos_qs = RegistroTiempo.objects.all().order_by('time')
    equipos_qs = base_equipos_qs.select_related('judge').prefetch_related(
        Prefetch('times', queryset=tiempos_qs, to_attr='prefetched_tiempos')
    )
    if categoria_filtro:
        equipos_qs = equipos_qs.filter(category=categoria_filtro)

    resumen = _procesar_equipos(equipos_qs)
    equipos_calificados = resumen['equipos_calificados_list']
    equipos_descalificados = resumen['equipos_descalificados_list']
    equipos_list = equipos_calificados + equipos_descalificados

    categorias_disponibles = set(
        base_equipos_qs.values_list('category', flat=True).distinct()
    )
    categorias = [
        {'value': cat_key, 'label': cat_label, 'selected': cat_key == categoria_filtro}
        for cat_key, cat_label in CATEGORIA_CHOICES
        if cat_key in categorias_disponibles
    ]
    categoria_activa_label = next(
        (c['label'] for c in categorias if c['selected']),
        'Clasificación general',
    )

    if competencias_activas is None:
        competencias_activas = list(
            Competencia.objects.filter(is_active=True).order_by('-is_running', '-datetime')
        )

    # Cronómetro de carrera calculado con la hora del servidor, para no depender
    # del reloj (posiblemente desfasado) del dispositivo de cada espectador.
    clock_elapsed_ms = ''
    if competencia.started_at:
        fin = competencia.finished_at if not competencia.is_running else None
        clock_elapsed_ms = max(
            0, int(((fin or timezone.now()) - competencia.started_at).total_seconds() * 1000)
        )

    if clock_elapsed_ms != '':
        clock_display = _formatear_hms(clock_elapsed_ms)
    elif competencia.finished_at:
        clock_display = '--:--:--'
    else:
        clock_display = '00:00:00'

    return {
        'clock_elapsed_ms': clock_elapsed_ms,
        'clock_display': clock_display,
        'competencia': competencia,
        'competencias_activas': competencias_activas,
        'equipos': equipos_list,
        'equipos_calificados': len(equipos_calificados),
        'equipos_descalificados': len(equipos_descalificados),
        'total_equipos': len(equipos_list),
        'total_inscritos': total_inscritos,
        'en_curso': competencia.is_running,
        'categorias': categorias,
        'categoria_filtro': categoria_filtro,
        'categoria_activa_label': categoria_activa_label,
        'podio_slots': resumen['podio_slots'],
        'lider': resumen['lider'],
        'escoltas': resumen['escoltas'],
        'mejor_marca_global_formateada': resumen['mejor_marca_global_formateada'],
        'mejor_marca_equipo_nombre': resumen['mejor_marca_equipo_nombre'],
    }


def competencia_list_view(request):
    """
    Ruta raíz (/): muestra directamente los resultados de la competencia activa
    sin pasar por una pantalla intermedia de selección. Si no existe ninguna
    competencia activa publicada aún, muestra un estado informativo limpio.
    """
    competencias_activas = list(
        Competencia.objects.filter(is_active=True).order_by('-is_running', '-datetime')
    )
    if competencias_activas:
        context = _construir_contexto_competencia(
            request,
            competencias_activas[0],
            competencias_activas=competencias_activas,
        )
        return render(request, 'app/competencia_detail.html', context)

    return render(request, 'app/competencia_list.html', {'competencias': []})


def competencia_detail_view(request, pk):
    """Detalle de competencia activa con resultados en tiempo real."""
    competencia = get_object_or_404(Competencia, pk=pk, is_active=True)
    context = _construir_contexto_competencia(request, competencia)
    return render(request, 'app/competencia_detail.html', context)


def competencia_results_partial_view(request, pk):
    """Partial HTML para actualización en tiempo real por WebSocket."""
    competencia = get_object_or_404(Competencia, pk=pk, is_active=True)
    context = _construir_contexto_competencia(request, competencia)
    return render(request, 'app/partials/competencia_results.html', context)


def equipo_detail_view(request, pk):
    """Detalle de un equipo con su posición actual y el desglose de sus 15 marcas."""
    equipo = get_object_or_404(
        Equipo.objects.select_related('competition', 'judge'),
        pk=pk,
        competition__is_active=True,
    )
    competencia = equipo.competition

    # Calcular posición del equipo en su categoría dentro de la competencia
    tiempos_qs = RegistroTiempo.objects.all().order_by('time')
    equipos_cat_qs = Equipo.objects.filter(
        competition=competencia,
        category=equipo.category,
    ).prefetch_related(
        Prefetch('times', queryset=tiempos_qs, to_attr='prefetched_tiempos')
    )
    resumen_cat = _procesar_equipos(equipos_cat_qs)
    posicion_categoria = None
    diferencia_lider_cat = "—"
    for eq_cat in resumen_cat['equipos_calificados_list']:
        if eq_cat.pk == equipo.pk:
            posicion_categoria = eq_cat.posicion
            diferencia_lider_cat = eq_cat.diferencia_lider_formateada
            break

    # Registros individuales: primero tiempos válidos de menor a mayor, al final ausentes (0 ms)
    todos_registros = list(equipo.times.all())
    validos = sorted([r for r in todos_registros if r.time > 0], key=lambda r: r.time)
    ausentes = [r for r in todos_registros if r.time == 0]
    registros_list = validos + ausentes
    total_registros = len(registros_list)

    if registros_list:
        tiempo_total_ms = sum(r.time for r in registros_list)
        mejor_tiempo_ms = validos[0].time if validos else 0
        peor_tiempo_ms = validos[-1].time if validos else 0
        promedio_tiempo_ms = (
            sum(r.time for r in validos) // len(validos) if validos else 0
        )
        jugadores_ausentes = len(ausentes)
    else:
        tiempo_total_ms = 0
        mejor_tiempo_ms = 0
        peor_tiempo_ms = 0
        promedio_tiempo_ms = 0
        jugadores_ausentes = 0

    for idx, registro in enumerate(registros_list, 1):
        registro.orden = idx
        registro.es_mejor = registro.time > 0 and idx == 1
        registro.tiempo_formateado = _formatear_hms(registro.time)
        if registro.time == 0:
            registro.diferencia_mejor = "—"
            registro.pace_pct = 0
        else:
            delta = registro.time - mejor_tiempo_ms
            registro.diferencia_mejor = "Mejor marca" if delta == 0 else _formatear_diferencia(delta)
            if peor_tiempo_ms > mejor_tiempo_ms:
                ratio = (registro.time - mejor_tiempo_ms) / (peor_tiempo_ms - mejor_tiempo_ms)
                registro.pace_pct = int(round(62 + ratio * 38))
            else:
                registro.pace_pct = 100

    return render(request, 'app/equipo_detail.html', {
        'equipo': equipo,
        'competencia': competencia,
        'registros': registros_list,
        'total_registros': total_registros,
        'descalificado': jugadores_ausentes > 0,
        'posicion_categoria': posicion_categoria,
        'diferencia_lider_cat': diferencia_lider_cat,
        'tiempo_total_ms': tiempo_total_ms,
        'tiempo_total_formateado': _formatear_hms(tiempo_total_ms),
        'mejor_tiempo_formateado': _formatear_hms(mejor_tiempo_ms) if mejor_tiempo_ms > 0 else "—",
        'promedio_tiempo_formateado': _formatear_hms(promedio_tiempo_ms) if promedio_tiempo_ms > 0 else "—",
        'peor_tiempo_formateado': _formatear_hms(peor_tiempo_ms) if peor_tiempo_ms > 0 else "—",
        'jugadores_ausentes': jugadores_ausentes,
        'jugadores_completados': total_registros - jugadores_ausentes,
    })
