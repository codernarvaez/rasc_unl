import '../services/api_service.dart';

/// Mensaje para cuando el servidor no responde (502, 503 o 504).
///
/// Nginx devuelve 502 cuando el servidor de la aplicación está caído, reiniciándose
/// o saturado; no es un error del juez ni de sus datos.
const String mensajeServidorNoDisponible =
    'El servidor no está disponible en este momento.\n\n'
    'Espera unos minutos e intenta nuevamente.';

const Set<int> _codigosServidorNoDisponible = {502, 503, 504};

/// Indica si el error corresponde a un servidor caído o saturado (502, 503, 504).
bool esServidorNoDisponible(Object error) {
  if (error is ApiException && error.statusCode != null) {
    return _codigosServidorNoDisponible.contains(error.statusCode);
  }
  final texto = error.toString().toLowerCase();
  return RegExp(r'\b50[234]\b').hasMatch(texto) ||
      texto.contains('bad gateway') ||
      texto.contains('service unavailable') ||
      texto.contains('gateway timeout') ||
      texto.contains('servidor no está disponible');
}

/// Convierte un error en un texto que el juez pueda entender, sin detalles técnicos
/// como "ApiException" o "(Status: 502)".
String mensajeErrorAmigable(Object error) {
  if (esServidorNoDisponible(error)) return mensajeServidorNoDisponible;

  final texto = error.toString().toLowerCase();
  if (texto.contains('socketexception') ||
      texto.contains('failed host lookup') ||
      texto.contains('no hay conexión')) {
    return 'No hay conexión a internet.\n\nVerifica tu red e intenta nuevamente.';
  }
  if (texto.contains('timeout') || texto.contains('tiempo de espera')) {
    return 'El servidor tardó demasiado en responder.\n\nIntenta nuevamente.';
  }
  if (error is ApiException) return error.message;
  return 'Ocurrió un error inesperado.\n\nPor favor, intenta nuevamente.';
}
