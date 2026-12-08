# 📱 Movil-5K — Aplicación Móvil RASC-UNL

**App Flutter para cronometraje de competencias 5K por jueces**

---

## 📋 Descripción

Movil-5K es la aplicación móvil del sistema RASC-UNL, desarrollada en Flutter. Está diseñada para que los jueces de una carrera 5K registren los tiempos de los 15 participantes de sus equipos asignados. La app funciona con estrategia **offline-first**: los registros se almacenan primero en una base de datos local SQLite y luego se sincronizan con el servidor vía HTTP POST.

---

## 🏗️ Arquitectura

### Stack Tecnológico

| Componente | Tecnología | Paquete |
|---|---|---|
| **Framework** | Flutter | SDK ^3.8.1 |
| **Estado** | Provider | `provider: ^6.1.1` |
| **HTTP** | http | `http: ^1.2.0` |
| **WebSocket** | web_socket_channel | `web_socket_channel: ^3.0.1` |
| **Base de datos local** | SQLite | `sqflite: ^2.3.0` |
| **Almacenamiento clave-valor** | SharedPreferences | `shared_preferences: ^2.2.2` |
| **Conectividad** | connectivity_plus | `connectivity_plus: ^6.1.0` |
| **UUID** | uuid | `uuid: ^4.3.3` |
| **Fechas** | intl | `intl: ^0.19.0` |
| **Animaciones** | flutter_animate | `flutter_animate: ^4.5.0` |
| **Iconos** | font_awesome_flutter | `font_awesome_flutter: ^10.7.0` |

### Patrón de Arquitectura

La app sigue una arquitectura basada en **Provider + Repository + Services**:

```
┌──────────────────────────────────────────────────────────┐
│                       SCREENS (UI)                        │
│  LoginScreen │ EquiposAsignadosScreen │ TimerScreen │ ... │
└──────────────────────┬───────────────────────────────────┘
                       │ consume
                       ▼
┌──────────────────────────────────────────────────────────┐
│                     PROVIDERS (Estado)                    │
│              AuthProvider │ TimerProvider                 │
└──────────────────────┬───────────────────────────────────┘
                       │ usa
                       ▼
┌──────────────────────────────────────────────────────────┐
│                   REPOSITORY (Coordinador)                │
│                      AppRepository                        │
│  Orquesta: login, equipos, registros, WS, sincronización │
└──────────────────────┬───────────────────────────────────┘
                       │ delega a
                       ▼
┌──────────────────────────────────────────────────────────┐
│                     SERVICES (Acceso a datos)             │
│  ApiService │ WebSocketService │ DatabaseService │ ...    │
│  SyncService │ StorageService │ ConnectivityService       │
└──────────────────────┬───────────────────────────────────┘
                       │ accede a
                       ▼
┌──────────────────────────────────────────────────────────┐
│                    DATA SOURCES                           │
│  Servidor (HTTP/WS) │ SQLite Local │ SharedPreferences    │
└──────────────────────────────────────────────────────────┘
```

---

## 📁 Estructura del Proyecto

```
Movil-5K/
├── lib/
│   ├── main.dart                   # Punto de entrada, MultiProvider, rutas, SplashScreen
│   │
│   ├── config/
│   │   ├── api_config.dart         # URLs base (producción/desarrollo/emulador), endpoints, WS
│   │   └── theme.dart              # Tema visual de la app (colores, tipografía)
│   │
│   ├── models/
│   │   ├── competencia.dart        # Modelo Competencia (id, nombre, estado, fechas)
│   │   ├── equipo.dart             # Modelo Equipo (id, nombre, dorsal, categoría)
│   │   ├── juez.dart               # Modelo Juez (id, username, nombre, email)
│   │   └── registro_tiempo.dart    # Modelo RegistroTiempo (UUID, tiempo, componentes, sync)
│   │
│   ├── providers/
│   │   ├── auth_provider.dart      # Estado de autenticación (login, logout, sesión)
│   │   └── timer_provider.dart     # Estado del cronómetro (timer, registros, envío)
│   │
│   ├── repositories/
│   │   └── app_repository.dart     # Repositorio central (orquesta todos los servicios)
│   │
│   ├── services/
│   │   ├── api_service.dart        # Cliente HTTP con retry, backoff, refresh automático
│   │   ├── websocket_service.dart  # Cliente WebSocket con heartbeat y reconexión
│   │   ├── database_service.dart   # SQLite local (CRUD registros, sincronización)
│   │   ├── storage_service.dart    # SharedPreferences (tokens, juez, caché)
│   │   ├── sync_service.dart       # Sincronización de registros al servidor (HTTP POST)
│   │   ├── connectivity_service.dart # Verificación de red + ping al servidor
│   │   ├── competencia_service.dart  # Servicio de competencias
│   │   └── equipo_service.dart     # Servicio de equipos
│   │
│   ├── screens/
│   │   ├── login_screen.dart       # Pantalla de inicio de sesión
│   │   ├── equipos_asignados_screen.dart # Lista de equipos del juez
│   │   ├── timer_screen.dart       # Cronómetro principal + registro de tiempos
│   │   └── resultados_equipo_screen.dart # Resultados y tiempos del equipo
│   │
│   └── widgets/
│       ├── timer_display.dart      # Widget del cronómetro principal
│       ├── mini_timer_display.dart  # Cronómetro compacto
│       ├── countdown_banner.dart   # Banner de cuenta regresiva
│       ├── time_mark_card.dart     # Tarjeta de marca de tiempo
│       └── database_viewer_modal.dart # Modal para inspeccionar la DB local
│
├── assets/
│   ├── img/                        # Imágenes (logos UNL, logo APK)
│   └── data/
│       └── mock_data.json          # Datos mock para desarrollo
│
├── android/                        # Configuración nativa Android
├── pubspec.yaml                    # Dependencias y configuración Flutter
└── analysis_options.yaml           # Reglas de linting
```

---

## 📱 Pantallas y Flujo de Navegación

### Flujo Principal

```
┌─────────────┐     ┌─────────────┐     ┌──────────────────┐
│   Splash    │────▶│   Login     │────▶│  Equipos         │
│   Screen    │     │   Screen    │     │  Asignados       │
└─────────────┘     └─────────────┘     └────────┬─────────┘
      │                                          │
      │ (sesión activa)                          │ seleccionar equipo
      └──────────────────────────────────────────┤
                                                 ▼
                                        ┌──────────────────┐
                                        │   Timer Screen   │
                                        │  (Cronómetro)    │
                                        └────────┬─────────┘
                                                 │
                                                 ▼
                                        ┌──────────────────┐
                                        │  Resultados      │
                                        │  Equipo Screen   │
                                        └──────────────────┘
```

### Rutas

| Ruta | Pantalla | Descripción |
|---|---|---|
| `/` | `SplashScreen` | Logo + verificación de sesión guardada |
| `/login` | `LoginScreen` | Formulario de usuario/contraseña |
| `/equipos` | `EquiposAsignadosScreen` | Lista de equipos asignados al juez |
| `/timer` | `TimerScreen` | Cronómetro + botones de registro (pantalla principal) |
| `/resultados` | `ResultadosEquipoScreen` | Tabla de tiempos registrados del equipo |

### Descripción de Pantallas

#### 🔐 SplashScreen
- Muestra logo RASC UNL con gradiente azul
- Verifica si hay sesión guardada en SharedPreferences
- Redirige automáticamente a `/equipos` (sesión activa) o `/login`
- Conecta WebSocket al restaurar sesión

#### 🔑 LoginScreen
- Formulario con campos usuario y contraseña
- Validación en tiempo real
- Manejo de errores amigable (sin conexión, credenciales inválidas, usuario inactivo)
- Al loguearse: guarda tokens, obtiene datos del juez vía `/api/me/`, carga equipos

#### 📋 EquiposAsignadosScreen
- Lista de equipos asignados al juez autenticado
- Muestra: dorsal, nombre, categoría, estado de registros
- Indicadores de estado: pendiente, en progreso, sincronizado
- Escucha eventos WebSocket (inicio/fin de competencia)
- Banner de cuenta regresiva si la competencia no ha iniciado

#### ⏱️ TimerScreen
- **Cronómetro central**: Reloj en tiempo real sincronizado con `started_at` del servidor
- **Botón de marca**: Registra el tiempo actual como marca para un participante
- **15 slots**: Muestra los 15 registros (completos/pendientes)
- **Botón de envío**: Sincroniza los 15 registros al servidor vía HTTP POST
- **Indicador de estado**: Muestra si está online/offline y estado de sincronización
- **Almacenamiento local**: Cada marca se guarda inmediatamente en SQLite

#### 📊 ResultadosEquipoScreen
- Tabla con los 15 tiempos registrados
- Estadísticas: tiempo total, mejor tiempo, peor tiempo
- Estado de sincronización por registro
- Indicador de participantes ausentes (penalizados con tiempo = 0)

---

## 🔧 Servicios Detallados

### `ApiService`
Cliente HTTP centralizado que maneja toda la comunicación con la API REST.

**Características:**
- Keep-alive con `HttpClient` (hasta 12 conexiones por host)
- Retry automático con backoff exponencial (hasta 3 intentos)
- Reintentos en status 429, 502, 503, 504
- Refresh automático de token JWT en errores 401
- Timeouts configurables (conexión: 10s, respuesta: 15s)
- Parseo de errores de API con mensajes amigables

**Endpoints implementados:**
- `login()` / `logout()` / `getMe()` / `refreshToken()`
- `getCompetencias()` / `getCompetencia(id)`
- `getEquipos()` / `getEquipo(id)`
- `enviarRegistros(equipoId, registros)` — POST batch de 15 tiempos

### `WebSocketService`
Cliente WebSocket para recibir notificaciones en tiempo real del servidor.

**Características:**
- Autenticación JWT en query string (URL-encoded)
- Heartbeat automático cada 30 segundos (ping/pong)
- Reconexión automática con hasta 5 intentos (cada 3 segundos)
- Streams reactivos para mensajes y estado de conexión
- Manejo detallado de errores (403, timeout, token expirado)

**Mensajes recibidos:**
- `competencia_iniciada` — Activa cronómetro con `started_at` del servidor
- `competencia_detenida` — Detiene cronómetro
- `registros_actualizados` — Otro juez envió registros
- `conexion_establecida` — Estado inicial de la competencia
- `pong` — Heartbeat response

### `DatabaseService`
Servicio SQLite local para persistencia offline de registros.

**Tabla `registros_tiempo`:**
| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | Auto-increment |
| `id_registro` | TEXT UNIQUE | UUID v4 (idempotencia) |
| `equipo_id` | INTEGER | FK al equipo |
| `tiempo` | INTEGER | Milisegundos totales |
| `timestamp` | TEXT | ISO 8601 |
| `horas/minutos/segundos/milisegundos` | INTEGER | Componentes descompuestos |
| `sincronizado` | INTEGER | 0=pendiente, 1=sincronizado |
| `penalizado` | INTEGER | 0=normal, 1=penalizado (ausente) |

**Operaciones:**
- `insertRegistroTiempo()` — Guardar con `ConflictAlgorithm.replace`
- `getRegistrosByEquipo()` — Ordenados por tiempo ASC
- `getRegistrosNoSincronizados()` — Solo los pendientes
- `marcarComoSincronizado()` — Actualizar flag
- `eliminarRegistrosEquipo()` — Limpiar registros de un equipo
- `obtenerEstadisticas()` — Conteo total/pendientes/sincronizados

### `SyncService`
Servicio de sincronización de registros con el servidor vía HTTP POST.

**Flujo de sincronización:**
```
1. Verificar conectividad (WiFi/Mobile + ping al servidor)
2. Obtener registros no sincronizados de SQLite
3. Validar que sean exactamente 15 registros
4. Preparar payload con UUIDs para idempotencia
5. POST /api/equipos/{id}/registros/ (atómico)
6. Si éxito: marcar todos como sincronizados en SQLite
7. Si falla: mantener pendientes para reintento
```

### `StorageService`
SharedPreferences para datos ligeros persistentes.

**Datos almacenados:**
- `access_token` / `refresh_token` — Tokens JWT (con limpieza automática de caracteres inválidos)
- `juez_data` — JSON del juez autenticado
- `last_sync` — Timestamp de última sincronización
- `cache_competencias_json` — Caché de competencias
- `cache_equipos_json_{id}` — Caché de equipos por competencia

### `ConnectivityService`
Verificación de conectividad de red.

**Verificación de dos niveles:**
1. `connectivity_plus` — Verifica interfaz WiFi/Mobile activa
2. `Socket.connect()` — Ping TCP directo al servidor (timeout 5s)

---

## 🔄 Providers (Gestión de Estado)

### `AuthProvider`
Maneja el ciclo de vida de la sesión del juez.

| Propiedad | Tipo | Descripción |
|---|---|---|
| `juez` | `Juez?` | Datos del juez autenticado |
| `competencias` | `List<Competencia>` | Competencias disponibles |
| `isLoading` | `bool` | Indicador de carga |
| `isAuthenticated` | `bool` | Si hay sesión activa |
| `error` | `String?` | Mensaje de error amigable |

**Métodos:**
- `login(username, password)` — Autenticar y cargar datos
- `loadSavedSession()` — Restaurar sesión desde SharedPreferences + conectar WS
- `logout()` — Limpiar datos y desconectar
- `refreshToken()` — Refrescar access token (auto-logout si falla)
- `connectWebSocket()` — Establecer conexión WS

**Errores amigables:**
- `SocketException` → "No hay conexión a internet"
- `401` → "Usuario o contraseña incorrectos"
- `403` → "Usuario inactivo"
- `500` → "Error en el servidor"
- `TimeoutException` → "La solicitud tardó demasiado"

### `TimerProvider`
Maneja el cronómetro, los registros de tiempo y la sincronización.

- Controla el estado del cronómetro (activo/pausado/detenido)
- Gestiona la lista de 15 marcas de tiempo por equipo
- Coordina el envío batch al servidor
- Recibe actualizaciones de competencia vía WebSocket
- Comparte `AppRepository` con `AuthProvider` vía `ChangeNotifierProxyProvider`

---

## 📊 Modelos de Datos

### `Competencia`
```dart
class Competencia {
  final int id;
  final String nombre;
  final DateTime fechaHora;
  final bool activa;
  final bool enCurso;
  final DateTime? fechaInicio;   // started_at del servidor
  final DateTime? fechaFin;      // finished_at del servidor
}
```
Propiedades calculadas: `haComenzado`, `estaEnProgreso`, `estaPorComenzar`, `tiempoRestante`, `estadoActual`

### `Equipo`
```dart
class Equipo {
  final int id;
  final String nombre;
  final int dorsal;
  final String categoria;         // 'estudiantes' | 'interfacultades'
  final String? categoriaDisplay; // Texto legible
  final int competenciaId;
  final String competenciaNombre;
  final String? juezUsername;
}
```

### `RegistroTiempo`
```dart
class RegistroTiempo {
  final String idRegistro;    // UUID v4 (idempotencia)
  final int equipoId;
  final int tiempo;           // Milisegundos totales
  final DateTime timestamp;
  final int horas, minutos, segundos, milisegundos;
  bool sincronizado;
  final bool penalizado;      // true = participante ausente (0ms)
}
```
- Factory `fromTiempoTotal()` — Calcula componentes desde milisegundos
- Serialización: `toJson()` (servidor), `toDbMap()` (SQLite), `fromDbMap()`

### `Juez`
```dart
class Juez {
  final int id;
  final String username;
  final String firstName;
  final String lastName;
  final String? email;
  final String fullName;
}
```

---

## ⚙️ Configuración de la API

### `ApiConfig` (`lib/config/api_config.dart`)

La configuración se adapta automáticamente según el entorno:

| Entorno | URL Base | Selección |
|---|---|---|
| **Producción** | `https://activate.unl.edu.ec` | `isProduction = true` |
| **Desarrollo local** | `http://192.168.0.108:80` | `isProduction = false` |
| **Emulador Android** | `http://10.0.2.2:80` | `isEmulator = true` |
| **Web** | `http://127.0.0.1:80` | Detección automática con `kIsWeb` |

**WebSocket URL**: Se genera automáticamente reemplazando `http://` → `ws://` o `https://` → `wss://`

**Endpoints definidos:**
- `/api/login/`, `/api/logout/`, `/api/token/refresh/`, `/api/me/`
- `/api/competencias/`, `/api/equipos/`

---

## 🔐 Flujo de Autenticación

```
┌─────────┐     POST /api/login/      ┌──────────┐
│  Login  │ ─────────────────────────▶│ Servidor │
│  Screen │     {username, password}   │          │
│         │◀────────────────────────── │          │
│         │     {access, refresh}      └──────────┘
└────┬────┘
     │
     │  1. Guardar tokens en SharedPreferences
     │  2. GET /api/me/ → obtener datos del juez
     │  3. Guardar juez en SharedPreferences
     │  4. GET /api/competencias/ → cargar competencias
     │  5. GET /api/equipos/ → cargar equipos del juez
     │  6. Conectar WebSocket
     │
     ▼
┌──────────────────┐
│ Equipos Asignados│
│     Screen       │
└──────────────────┘
```

### Restauración de Sesión
Al abrir la app, el `SplashScreen` verifica:
1. ¿Hay access token en SharedPreferences?
2. ¿Es válido? (se intenta usar)
3. Si expira: refresh automático con refresh token
4. Si todo falla: redirige a Login

---

## 🚀 Instalación y Ejecución

### Requisitos
- Flutter SDK ^3.8.1
- Android Studio / VS Code con extensión Flutter
- Dispositivo Android o emulador

### Configuración

```bash
# 1. Navegar al directorio
cd Movil-5K

# 2. Instalar dependencias
flutter pub get

# 3. Configurar URL del servidor
#    Editar lib/config/api_config.dart:
#    - isProduction = false (para desarrollo)
#    - _developmentUrl = 'http://<IP_DEL_SERVIDOR>:8000'

# 4. Ejecutar en dispositivo/emulador
flutter run

# 5. Generar APK de release
flutter build apk --release
```

### Generar Icono de la App

```bash
flutter pub run flutter_launcher_icons
```

La configuración del icono está en `pubspec.yaml`:
- Android: `assets/img/logoAPK.png`
- Fondo adaptativo: `#FFFFFF`

---

## 🌐 Compatibilidad de Plataformas

| Plataforma | Soporte | Notas |
|---|---|---|
| **Android** | ✅ Principal | Plataforma objetivo |
| **Windows** | ✅ Desarrollo | Requiere `sqflite_common_ffi` |
| **Linux** | ✅ Desarrollo | Requiere `sqflite_common_ffi` |
| **iOS** | ⚠️ Configurado | No probado en producción |
| **Web** | ⚠️ Parcial | Sin SQLite nativo |
| **macOS** | ⚠️ Configurado | No probado |

---

## 📝 Notas Técnicas

### Offline-First
Los registros de tiempo se guardan **siempre** en SQLite local antes de enviarlos al servidor. Esto garantiza que no se pierdan datos si hay cortes de red durante la competencia. La sincronización se hace cuando el juez completa los 15 registros y tiene conectividad.

### Idempotencia
Cada `RegistroTiempo` tiene un UUID v4 generado en el cliente. Si el envío HTTP falla y se reintenta, el servidor usa `bulk_create(ignore_conflicts=True)` con el UUID como clave primaria para evitar duplicados.

### Orientación Portrait
La app fuerza orientación vertical (`portraitUp`/`portraitDown`) para mejor experiencia de uso en competencias.

### Limpieza de Tokens
Los tokens JWT se limpian agresivamente de caracteres inválidos (`#`, `\n`, `\r`, `\t`, espacios) en múltiples puntos: al recibirlos del servidor, al guardarlos en SharedPreferences, y al recuperarlos para uso.

### Cronómetro sincronizado
El cronómetro del `TimerScreen` se sincroniza con el `started_at` del servidor recibido por WebSocket, no con la hora local del dispositivo. Esto garantiza que todos los jueces ven el mismo tiempo de competencia.
