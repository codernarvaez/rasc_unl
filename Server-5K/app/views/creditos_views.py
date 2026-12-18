"""
Módulo: creditos_views
Página pública de créditos con el equipo de desarrollo de RASC-UNL.

Para actualizar la información de los desarrolladores solo se edita la lista
EQUIPO_DESARROLLO. El campo 'imagen' es opcional y acepta:
  - una ruta dentro de /static (p. ej. 'img/equipo/dev1.jpg'), o
  - una URL absoluta (p. ej. 'https://github.com/usuario.png').
Si se deja en None se muestra un avatar con las iniciales del nombre.
"""

from django.shortcuts import render
from django.templatetags.static import static


EQUIPO_DESARROLLO = (
    {
        'nombre': 'Darwin Andres Sarango Soto',
        'github': 'https://github.com/DarwinSarango',
        'linkedin': 'https://www.linkedin.com/in/darwin-andres-sarango-soto-215304457',
        'email': 'darwin.a.sarango@unl.edu.ec',
        'imagen': None,
    },
    {
        'nombre': 'Jhostin Alexander Tapia Marquez',
        'github': 'https://github.com/JhostinTapia',
        'linkedin': 'https://www.linkedin.com/in/jhostin-alexander-tapia-marquez-560306457',
        'email': 'jhostin.tapia@unl.edu.ec',
        'imagen': None,
    },
    {
        'nombre': 'Jostin Santiago Jimenez Ulloa',
        'github': 'https://github.com/Axlmd16',
        'linkedin': 'https://www.linkedin.com/in/jostin-santiago-jimenez-ulloa-370a8a279',
        'email': 'jostin.jimenez@unl.edu.ec',
        'imagen': None,
    },
)


def _iniciales(nombre: str) -> str:
    """Devuelve hasta dos iniciales del nombre para el avatar de respaldo."""
    partes = [p for p in nombre.split() if p]
    if not partes:
        return '?'
    if len(partes) == 1:
        return partes[0][0].upper()
    # Con dos nombres y dos apellidos se usa el primer nombre y el primer apellido.
    apellido = partes[2] if len(partes) >= 4 else partes[-1]
    return (partes[0][0] + apellido[0]).upper()


def _usuario_desde_url(url: str) -> str:
    """Extrae el último segmento de una URL de perfil (usuario de GitHub/LinkedIn)."""
    if not url:
        return ''
    return url.rstrip('/').rsplit('/', 1)[-1]


def _resolver_imagen(imagen):
    if not imagen:
        return None
    if imagen.startswith(('http://', 'https://', '/')):
        return imagen
    return static(imagen)


def creditos_view(request):
    """Página de créditos: equipo de desarrollo del sistema."""
    desarrolladores = [
        {
            **dev,
            'iniciales': _iniciales(dev['nombre']),
            'imagen_url': _resolver_imagen(dev.get('imagen')),
            'github_usuario': _usuario_desde_url(dev.get('github', '')),
        }
        for dev in EQUIPO_DESARROLLO
    ]
    return render(request, 'app/creditos.html', {'desarrolladores': desarrolladores})
