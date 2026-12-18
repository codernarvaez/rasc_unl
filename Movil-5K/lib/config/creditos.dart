/// Información del equipo de desarrollo mostrada en la pantalla de créditos.
///
/// Para actualizar los datos solo se edita la lista [equipoDesarrollo].
/// El campo [Desarrollador.imagen] es opcional y acepta:
///   - un asset local, p. ej. 'assets/img/equipo/dev1.png'
///     (colocar el archivo en assets/img/equipo/), o
///   - una URL absoluta, p. ej. 'https://github.com/usuario.png'.
/// Si se deja en null se muestra un avatar con las iniciales del nombre.
class Desarrollador {
  final String nombre;
  final String github;
  final String linkedin;
  final String email;
  final String? imagen;

  const Desarrollador({
    required this.nombre,
    required this.github,
    required this.linkedin,
    required this.email,
    this.imagen,
  });

  /// Hasta dos iniciales del nombre, para el avatar de respaldo.
  String get iniciales {
    final partes = nombre.trim().split(RegExp(r'\s+'));
    if (partes.isEmpty || partes.first.isEmpty) return '?';
    if (partes.length == 1) return partes.first[0].toUpperCase();
    // Con dos nombres y dos apellidos se usa el primer nombre y el primer apellido.
    final apellido = partes.length >= 4 ? partes[2] : partes.last;
    return (partes.first[0] + apellido[0]).toUpperCase();
  }

  /// Último segmento de una URL de perfil (usuario de GitHub o LinkedIn).
  static String usuarioDesdeUrl(String url) {
    final limpio = url.endsWith('/') ? url.substring(0, url.length - 1) : url;
    return limpio.split('/').last;
  }
}

const List<Desarrollador> equipoDesarrollo = [
  Desarrollador(
    nombre: 'Darwin Andres Sarango Soto',
    github: 'https://github.com/DarwinSarango',
    linkedin: 'https://www.linkedin.com/in/darwin-andres-sarango-soto-215304457',
    email: 'darwin.a.sarango@unl.edu.ec',
    imagen: null,
  ),
  Desarrollador(
    nombre: 'Jhostin Alexander Tapia Marquez',
    github: 'https://github.com/JhostinTapia',
    linkedin: 'https://www.linkedin.com/in/jhostin-alexander-tapia-marquez-560306457',
    email: 'jhostin.tapia@unl.edu.ec',
    imagen: null,
  ),
  Desarrollador(
    nombre: 'Jostin Santiago Jimenez Ulloa',
    github: 'https://github.com/Axlmd16',
    linkedin: 'https://www.linkedin.com/in/jostin-santiago-jimenez-ulloa-370a8a279',
    email: 'jostin.jimenez@unl.edu.ec',
    imagen: null,
  ),
];
