import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../config/creditos.dart';
import '../config/theme.dart';

/// Pantalla informativa de créditos con el equipo de desarrollo.
///
/// Es una pantalla de solo lectura: no depende de providers, red ni base de
/// datos, por lo que se puede abrir desde cualquier punto sin afectar el
/// cronometraje ni la sesión del juez.
class CreditosScreen extends StatelessWidget {
  const CreditosScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [AppTheme.blueLight, AppTheme.blueMedium, AppTheme.blueDark],
          ),
        ),
        child: Stack(
          children: [
            // Fondo curvo decorativo (mismo patrón que el resto de pantallas)
            Positioned.fill(
              child: Column(
                children: [
                  Expanded(flex: 2, child: Container()),
                  Expanded(
                    flex: 8,
                    child: Container(
                      decoration: BoxDecoration(
                        color: Colors.grey.shade50,
                        borderRadius: const BorderRadius.only(
                          topLeft: Radius.circular(40),
                          topRight: Radius.circular(40),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            SafeArea(
              child: Column(
                children: [
                  _buildHeader(context),
                  Expanded(
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(20, 8, 20, 32),
                      children: [
                        for (final dev in equipoDesarrollo) ...[
                          _DevCard(dev: dev),
                          const SizedBox(height: 16),
                        ],
                        const SizedBox(height: 8),
                        Text(
                          'RASC UNL · Universidad Nacional de Loja',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 4, 20, 16),
      child: Row(
        children: [
          IconButton(
            tooltip: 'Volver',
            icon: const Icon(Icons.arrow_back, color: Colors.white),
            onPressed: () => Navigator.of(context).maybePop(),
          ),
          const SizedBox(width: 4),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Icon(Icons.code, color: Colors.white, size: 22),
          ),
          const SizedBox(width: 12),
          const Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Créditos',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                  ),
                ),
                Text(
                  'Equipo de desarrollo',
                  style: TextStyle(fontSize: 13, color: Colors.white70),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _DevCard extends StatelessWidget {
  final Desarrollador dev;

  const _DevCard({required this.dev});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.08),
            blurRadius: 16,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        children: [
          Row(
            children: [
              _DevAvatar(dev: dev),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'DESARROLLADOR',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.4,
                        color: AppTheme.secondaryColor,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      dev.nombre,
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _ContactTile(
            icon: FontAwesomeIcons.github,
            label: 'GitHub',
            value: Desarrollador.usuarioDesdeUrl(dev.github),
            uri: Uri.parse(dev.github),
            copyText: dev.github,
          ),
          const SizedBox(height: 8),
          _ContactTile(
            icon: FontAwesomeIcons.linkedinIn,
            label: 'LinkedIn',
            uri: Uri.parse(dev.linkedin),
            copyText: dev.linkedin,
          ),
          const SizedBox(height: 8),
          _ContactTile(
            icon: FontAwesomeIcons.envelope,
            label: 'Correo',
            value: dev.email,
            uri: Uri(scheme: 'mailto', path: dev.email),
            copyText: dev.email,
          ),
        ],
      ),
    );
  }
}

class _DevAvatar extends StatelessWidget {
  final Desarrollador dev;

  const _DevAvatar({required this.dev});

  @override
  Widget build(BuildContext context) {
    final imagen = dev.imagen;
    Widget contenido = _iniciales();

    if (imagen != null && imagen.isNotEmpty) {
      Widget errorBuilder(BuildContext _, Object __, StackTrace? ___) =>
          _iniciales();
      contenido = imagen.startsWith('http')
          ? Image.network(imagen, fit: BoxFit.cover, errorBuilder: errorBuilder)
          : Image.asset(imagen, fit: BoxFit.cover, errorBuilder: errorBuilder);
    }

    return Container(
      width: 68,
      height: 68,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        border: Border.all(color: AppTheme.primaryColor, width: 2.5),
        boxShadow: [
          BoxShadow(
            color: AppTheme.primaryColor.withValues(alpha: 0.25),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: ClipOval(child: contenido),
    );
  }

  Widget _iniciales() {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [AppTheme.primaryColor, AppTheme.secondaryColor],
        ),
      ),
      alignment: Alignment.center,
      child: Text(
        dev.iniciales,
        style: const TextStyle(
          fontSize: 22,
          fontWeight: FontWeight.bold,
          color: Colors.white,
          letterSpacing: 1,
        ),
      ),
    );
  }
}

class _ContactTile extends StatelessWidget {
  final IconData icon;
  final String label;
  /// Texto secundario bajo la etiqueta; si es null solo se muestra [label].
  final String? value;
  final Uri uri;
  final String copyText;

  const _ContactTile({
    required this.icon,
    required this.label,
    this.value,
    required this.uri,
    required this.copyText,
  });

  Future<void> _abrir(BuildContext context) async {
    var abierto = false;
    try {
      abierto = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      abierto = false;
    }
    if (!abierto && context.mounted) {
      await _copiar(context, 'No se pudo abrir el enlace. Se copió al portapapeles.');
    }
  }

  Future<void> _copiar(BuildContext context, String mensaje) async {
    await Clipboard.setData(ClipboardData(text: copyText));
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(mensaje),
        behavior: SnackBarBehavior.floating,
        duration: const Duration(seconds: 2),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.grey.shade50,
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => _abrir(context),
        onLongPress: () => _copiar(context, '$label copiado al portapapeles'),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.grey.shade200),
          ),
          child: Row(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: AppTheme.primaryColor.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(8),
                ),
                alignment: Alignment.center,
                child: FaIcon(icon, size: 16, color: AppTheme.primaryColor),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: value == null
                    ? Text(
                        label,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.textPrimary,
                        ),
                      )
                    : Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            label,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              color: Colors.grey.shade500,
                            ),
                          ),
                          Text(
                            value!,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.textPrimary,
                            ),
                          ),
                        ],
                      ),
              ),
              Icon(Icons.open_in_new, size: 18, color: Colors.grey.shade400),
            ],
          ),
        ),
      ),
    );
  }
}
