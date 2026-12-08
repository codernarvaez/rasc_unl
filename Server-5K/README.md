# 🖥️ Server-5K — Backend del Sistema RASC-UNL

**API REST + WebSocket para cronometraje de competencias 5K**

---

## 📋 Descripción

Server-5K es el backend del sistema RASC-UNL. Provee una API REST para autenticación de jueces, gestión de competencias/equipos y registro de tiempos, además de un canal WebSocket para notificaciones en tiempo real. Incluye un panel de administración Django personalizado para la gestión completa del sistema y una interfaz web pública para visualizar resultados en vivo.

---

## 🏗️ Arquitectura

### Stack Tecnológico

| Componente | Tecnología | Versión |
|---|---|---|
| **Framework** | Django | 6.0 |
| **API REST** | Django REST Framework | 3.16.1 |
| **Servidor ASGI** | Daphne (Twisted) | 4.2.1 |
| **WebSocket** | Django Channels | 4.3.2 |
| **Channel Layer** | Channels Redis | 4.3.0 |
| **Base de datos** | PostgreSQL (prod) / SQLite (dev) | 16 |
| **Cache / Pub-Sub** | Redis | 7 |
| **Autenticación** | djangorestframework-simplejwt | 5.5.1 |
| **Documentación API** | drf-spectacular (Swagger + ReDoc) | 0.29.0 |
| **Archivos estáticos** | WhiteNoise | 6.11.0 |
| **CORS** | django-cors-headers | 4.9.0 |
| **Filtros** | django-filter | 25.2 |
| **Contenedores** | Docker + Docker Compose | - |
| **Gestor de paquetes** | uv (Astral) | latest |
| **Python** | CPython | 3.13 |

### Diagrama de Arquitectura

```
                    ┌─────────────────────────────────────────┐
                    │              DAPHNE (ASGI)               │
                    │         Puerto 8000 (HTTP + WS)          │
                    ├──────────────┬──────────────────────────┤
                    │   HTTP       │      WebSocket            │
                    │   Requests   │      Connections           │
                    ├──────────────┼──────────────────────────┤
                    │              │                            │
                    ▼              ▼                            │
              ┌──────────┐  ┌──────────────┐                  │
              │  Django   │  │  Channels    │                  │
              │  Views    │  │  Consumers   │                  │
              │  (DRF)    │  │  (Async)     │                  │
              └────┬──────┘  └──────┬───────┘                  │
                   │                │                           │
                   ▼                ▼                           │
              ┌──────────┐  ┌──────────────┐                  │
              │ Services │  │  Validators   │                  │
              │  Layer   │  │  (WS Auth)    │                  │
              └────┬─────┘  └──────────────┘                  │
                   │                                           │
                   ▼                                           │
              ┌──────────┐                                    │
              │  Models  │◀───── Django ORM ──────┐           │
              └────┬─────┘                        │           │
                   │                              │           │
              ┌────▼─────┐                  ┌─────▼─────┐     │
              │PostgreSQL│                  │   Redis   │◀────┘
              │  (Data)  │                  │  (Pub/Sub)│
              └──────────┘                  └───────────┘
```

---

## 📁 Estructura del Proyecto

```
Server-5K/
├── server/                     # Configuración del proyecto Django
│   ├── settings.py             # Configuración principal (DB, JWT, CORS, Redis, etc.)
│   ├── urls.py                 # URLs raíz (admin, API, docs, UI)
│   ├── asgi.py                 # Punto de entrada ASGI (HTTP + WebSocket)
│   └── wsgi.py                 # Punto de entrada WSGI (fallback)
│
├── app/                        # Aplicación principal
│   ├── models/                 # Modelos de datos
│   │   ├── competencia.py      # Competencia (nombre, estado, fechas)
│   │   ├── juez.py             # Juez (usuario independiente de Django User)
│   │   ├── equipo.py           # Equipo (dorsal, categoría, FK competencia/juez)
│   │   └── registrotiempo.py   # RegistroTiempo (UUID PK, tiempo en ms, componentes)
│   │
│   ├── views/                  # Vistas API y HTML
│   │   ├── auth_views.py       # Login, Logout, Me, RefreshToken
│   │   ├── competencia_views.py # CRUD Competencias (ViewSet)
│   │   ├── equipo_views.py     # CRUD Equipos (ViewSet, filtrado por juez)
│   │   ├── registro_views.py   # POST registros de tiempo (HTTP)
│   │   ├── admin_views.py      # Endpoints administrativos
│   │   └── html_views.py       # Vistas HTML (resultados públicos)
│   │
│   ├── serializers/            # Serializers DRF
│   │   └── serializers.py      # Competencia, Equipo, Juez, RegistroTiempo
│   │
│   ├── services/               # Capa de lógica de negocio
│   │   ├── competencia_service.py  # Iniciar/detener competencias + notificar WS
│   │   ├── registro_service.py     # Registrar tiempos (individual y batch)
│   │   └── results_service.py      # Cálculo de resultados y rankings
│   │
│   ├── websocket/              # Módulo WebSocket
│   │   ├── consumers.py        # JuezConsumer + CompetenciaPublicConsumer
│   │   ├── routing.py          # Rutas WebSocket
│   │   └── validators.py       # Validación JWT y permisos WS
│   │
│   ├── auth/                   # Autenticación personalizada
│   │   └── authentication.py   # JuezJWTAuthentication (JWT → modelo Juez)
│   │
│   ├── config/                 # Configuración de rutas
│   │   ├── urls.py             # URLs de la API REST
│   │   ├── ui_urls.py          # URLs de la interfaz web pública
│   │   └── routing.py          # Routing WebSocket
│   │
│   ├── utils/                  # Utilidades
│   │   ├── idempotency.py      # Generación de hashes, detección de duplicados
│   │   └── timestamps.py       # Formateo y parseo de tiempos
│   │
│   ├── admin.py                # Django Admin personalizado (cronómetro, botones)
│   ├── signals.py              # Señales Django (notificar WS al cambiar estado)
│   └── apps.py                 # Configuración de la app
│
├── templates/                  # Templates HTML
│   ├── base.html               # Template base
│   ├── admin/                  # Templates personalizados del admin
│   └── app/                    # Templates de la interfaz pública
│
├── static/                     # Archivos estáticos (CSS, JS)
├── Dockerfile                  # Imagen Docker (Python 3.13-slim + uv)
├── docker-compose.yml          # PostgreSQL + Redis + Django/Daphne
├── pyproject.toml              # Dependencias del proyecto (uv)
├── requirements.txt            # Dependencias compiladas (uv pip compile)
├── manage.py                   # CLI de Django
└── .env.example                # Variables de entorno ejemplo
```

---

## 📊 Modelo de Datos

### Diagrama Entidad-Relación

```
┌───────────────────┐       ┌───────────────────┐
│    Competencia    │       │       Juez         │
├───────────────────┤       ├───────────────────┤
│ id (PK)          │       │ id (PK)           │
│ name             │       │ username (unique)  │
│ datetime         │       │ password (hashed)  │
│ is_active        │       │ first_name         │
│ is_running       │       │ last_name          │
│ started_at       │       │ email              │
│ finished_at      │       │ is_active          │
└────────┬──────────┘       │ created_at         │
         │                  └─────────┬──────────┘
         │ 1:N                        │ 1:N
         ▼                            ▼
┌────────────────────────────────────────────┐
│                  Equipo                    │
├────────────────────────────────────────────┤
│ id (PK)                                    │
│ name                                       │
│ number (dorsal)                             │
│ category (estudiantes|interfacultades)      │
│ competition_id (FK → Competencia)          │
│ judge_id (FK → Juez, nullable)             │
│ UNIQUE(competition, number)                │
└─────────────────────┬──────────────────────┘
                      │ 1:N
                      ▼
┌─────────────────────────────────────────────┐
│              RegistroTiempo                  │
├─────────────────────────────────────────────┤
│ record_id (PK, UUID v4)                      │
│ team_id (FK → Equipo)                        │
│ time (BigInteger, milisegundos totales)       │
│ hours / minutes / seconds / milliseconds     │
│ created_at                                   │
│ INDEX(team, time)                            │
└─────────────────────────────────────────────┘
```

### Descripción de Modelos

#### `Competencia`
Representa una carrera 5K. Tiene estados: **Programada** → **En Curso** → **Finalizada**. Solo una competencia puede estar en curso a la vez. Al iniciar/detener, notifica a todos los jueces conectados vía WebSocket.

#### `Juez`
Modelo independiente de `django.contrib.auth.User`. Implementa `set_password()`/`check_password()` con hashers de Django. Expone propiedades `is_authenticated` e `is_anonymous` para compatibilidad con DRF.

#### `Equipo`
Equipo participante con dorsal único por competencia. Categorías: `estudiantes` (Estudiantes por Equipos) e `interfacultades` (Interfacultades por Equipos). Máximo 15 registros de tiempo por equipo.

#### `RegistroTiempo`
Registro individual de tiempo con UUID como clave primaria (para idempotencia). Almacena el tiempo tanto como `BigInteger` total en milisegundos como en componentes descompuestos (h/m/s/ms). El método `save()` sincroniza automáticamente entre componentes y total.

---

## 🔌 API REST

### Base URL: `/api/`

### Autenticación

| Método | Endpoint | Descripción | Auth |
|---|---|---|---|
| `POST` | `/api/login/` | Login de juez (devuelve access + refresh JWT) | ❌ |
| `POST` | `/api/logout/` | Logout (blacklist del refresh token) | ✅ |
| `GET` | `/api/me/` | Información del juez autenticado | ✅ |
| `POST` | `/api/token/refresh/` | Refrescar access token | ❌ |

### Competencias

| Método | Endpoint | Descripción | Auth |
|---|---|---|---|
| `GET` | `/api/competencias/` | Listar competencias | ✅ |
| `GET` | `/api/competencias/{id}/` | Detalle de competencia | ✅ |

### Equipos

| Método | Endpoint | Descripción | Auth |
|---|---|---|---|
| `GET` | `/api/equipos/` | Listar equipos (filtrado por juez autenticado) | ✅ |
| `GET` | `/api/equipos/{id}/` | Detalle de equipo | ✅ |

### Registros de Tiempo

| Método | Endpoint | Descripción | Auth |
|---|---|---|---|
| `POST` | `/api/equipos/{id}/registros/` | Enviar 15 registros de tiempo (atómico) | ✅ |
| `GET` | `/api/equipos/{id}/registros/estado/` | Estado de registros del equipo | ✅ |

#### Ejemplo — POST `/api/equipos/{id}/registros/`

**Request:**
```json
{
  "registros": [
    {
      "id_registro": "550e8400-e29b-41d4-a716-446655440000",
      "tiempo": 125000,
      "horas": 0,
      "minutos": 2,
      "segundos": 5,
      "milisegundos": 0
    }
  ]
}
```

**Response (201 Created):**
```json
{
  "exito": true,
  "mensaje": "Registros guardados exitosamente",
  "equipo_id": 1,
  "equipo_nombre": "Los Veloces",
  "equipo_dorsal": 7,
  "total_guardados": 15,
  "registros": [...]
}
```

### Otros Endpoints

| Método | Endpoint | Descripción | Auth |
|---|---|---|---|
| `GET` | `/api/health/` | Health check (Docker) | ❌ |
| `GET` | `/api/admin/estado-competencias/` | Estado de competencias (admin) | ❌ |

### Documentación Interactiva

| URL | Herramienta |
|---|---|
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |
| `/api/schema/` | OpenAPI 3.0 Schema (JSON) |

---

## 🔌 WebSocket

### Rutas WebSocket

| Ruta | Consumer | Autenticación | Descripción |
|---|---|---|---|
| `ws/juez/{juez_id}/?token=JWT` | `JuezConsumer` | JWT en query string | Canal privado del juez |
| `ws/competencia/{competencia_id}/` | `CompetenciaPublicConsumer` | Ninguna | Canal público de resultados |

### JuezConsumer — Flujo de Conexión

```
Cliente                                 Servidor
  │                                        │
  │── ws://host/ws/juez/5/?token=eyJ... ──▶│
  │                                        │── Validar JWT
  │                                        │── Verificar juez activo
  │                                        │── Verificar juez_id coincide
  │                                        │── Verificar competencia activa
  │                                        │── Unir a grupo competencia_{id}
  │◀── conexion_establecida ──────────────│
  │    {competencia: {id, nombre, en_curso}}│
  │                                        │
  │── {tipo: "ping"} ────────────────────▶│
  │◀── {tipo: "pong"} ──────────────────── │
  │                                        │
  │◀── competencia_iniciada ───────────── │  (admin inicia competencia)
  │    {competencia: {started_at}}         │
  │                                        │
  │◀── registros_actualizados ──────────── │  (otro juez envió registros)
  │    {equipo: {id, nombre}, total}       │
  │                                        │
  │◀── competencia_detenida ──────────── │  (admin detiene competencia)
  │    {competencia: {finished_at}}        │
  │                                        │
```

### Códigos de Cierre WebSocket

| Código | Significado |
|---|---|
| `4000` | Error de validación de token |
| `4001` | Token no proporcionado |
| `4002` | Token inválido o juez inactivo |
| `4003` | juez_id de URL no coincide con token |
| `4004` | No hay competencia activa |

### Mensajes del Servidor → Cliente

| Tipo | Descripción |
|---|---|
| `conexion_establecida` | Conexión exitosa, incluye estado de competencia |
| `competencia_iniciada` | La competencia ha iniciado (incluye `started_at`) |
| `competencia_detenida` | La competencia ha finalizado (incluye `finished_at`) |
| `registros_actualizados` | Nuevos registros guardados (incluye equipo y totales) |
| `pong` | Respuesta a heartbeat |
| `error` | Error con mensaje descriptivo |

---

## 🔐 Autenticación JWT Personalizada

### Flujo de Autenticación

```
1. POST /api/login/ {username, password}
   ↓
2. Verificar Juez.objects.filter(username__iexact=...) + check_password()
   ↓
3. Generar RefreshToken con claims: {juez_id, username}
   ↓
4. Retornar {access, refresh}
   ↓
5. Cada request: Authorization: Bearer <access_token>
   ↓
6. JuezJWTAuthentication.get_user() → extrae juez_id del token → Juez.objects.get()
```

### Configuración JWT

| Parámetro | Valor |
|---|---|
| `ACCESS_TOKEN_LIFETIME` | 60 minutos |
| `REFRESH_TOKEN_LIFETIME` | 7 días |
| `ALGORITHM` | HS256 |
| `AUTH_HEADER_TYPES` | `Bearer` |
| `BLACKLIST_AFTER_ROTATION` | Sí |

---

## ⚙️ Capa de Servicios

### `CompetenciaService`
- `iniciar_competencia(id)` — Valida que no haya otra en curso, cambia estado y notifica por WebSocket
- `detener_competencia(id)` — Cambia estado, guarda `finished_at` y notifica
- `_notificar_jueces_competencia(...)` — Envía `group_send` al canal Redis

### `RegistroService`
- `registrar_tiempo(juez, equipo_id, ...)` — Registro individual con idempotencia UUID
- `registrar_batch_sync(juez, equipo_id, registros)` — Registro atómico de hasta 15 tiempos (HTTP)
- `registrar_batch(...)` — Versión async para WebSocket
- Validaciones: competencia en curso, equipo pertenece al juez, máximo 15 registros, duplicados

### `ResultsService`
- `obtener_resultados_equipo(equipo_id)` — Estadísticas: total, promedio, mejor tiempo
- `obtener_ranking_competencia(competencia_id)` — Ranking ordenado por mejor tiempo

---

## 🛡️ Django Admin Personalizado

El panel de administración (`/admin/`) incluye:

### Competencia
- **Lista**: nombre, fecha, estado con badge de color (Programada/En Curso/Finalizada), cronómetro inline en tiempo real, conteo de equipos y registros
- **Acciones**: Botones Iniciar/Detener con confirmación, acciones batch
- **Inline**: Equipos de la competencia con conteo de registros

### Juez
- **Formulario**: Campos de contraseña con confirmación, hash automático
- **Lista**: Username, nombre completo, equipos asignados, estado activo

### Equipo
- **Lista**: Dorsal, nombre, categoría, competencia, juez, registros
- **Inline**: Registros de tiempo con formato legible

### RegistroTiempo
- **Lista**: ID corto, equipo con dorsal, competencia, tiempo formateado
- Solo lectura (los registros se crean desde la app móvil)

---

## 🌐 Interfaz Web Pública

Accesible desde la raíz del sitio (`/`):

| Ruta | Vista | Descripción |
|---|---|---|
| `/` | `competencia_list_view` | Listado de competencias activas |
| `/{id}/` | `competencia_detail_view` | Resultados con tabla de posiciones en tiempo real |
| `/{id}/partial/` | `competencia_results_partial_view` | Partial HTML para refresco vía AJAX/WebSocket |
| `/equipo/{id}/` | `equipo_detail_view` | Detalle de un equipo con todos sus registros |

### Características
- **Tiempo real**: El partial view se refresca vía WebSocket cuando llegan nuevos registros
- **Categorías**: Filtro por Estudiantes / Interfacultades
- **Descalificación**: Equipos con participantes ausentes (tiempo = 0) se separan
- **Posiciones**: Ranking automático por tiempo total acumulado

---

## 📡 Señales Django (`signals.py`)

| Señal | Modelo | Trigger | Acción |
|---|---|---|---|
| `pre_save` | `Competencia` | Antes de guardar | Almacena estado previo de `is_running` |
| `post_save` | `Competencia` | Después de guardar | Si `is_running` cambió, notifica por WebSocket |

Esto permite que los cambios desde Django Admin se propaguen automáticamente a los jueces conectados.

---

## 🚀 Instalación y Ejecución

### Desarrollo Local

```bash
# 1. Clonar y navegar al directorio
cd Server-5K

# 2. Instalar dependencias con uv
uv sync

# 3. Copiar variables de entorno
cp .env.example .env
# Editar .env (DEBUG=True, sin POSTGRES_DB para usar SQLite)

# 4. Ejecutar migraciones
python manage.py migrate

# 5. Crear superusuario
python manage.py createsuperuser

# 6. Ejecutar servidor de desarrollo
# NOTA: Daphne es necesario para WebSocket
daphne -b 127.0.0.1 -p 8000 server.asgi:application

# Redis debe estar corriendo para WebSocket:
# docker run -d -p 6379:6379 redis:7-alpine
```

### Producción con Docker

```bash
# 1. Configurar variables de entorno
cp .env.example .env
# Editar .env con valores seguros:
#   SECRET_KEY=<clave-segura>
#   DEBUG=False
#   POSTGRES_PASSWORD=<contraseña-segura>
#   ALLOWED_HOSTS=<tu-dominio>
#   CORS_ALLOWED_ORIGINS=<orígenes-permitidos>

# 2. Levantar servicios
docker compose up -d

# 3. Ver logs
docker compose logs -f

# 4. Crear superusuario (primera vez)
docker compose exec web python manage.py createsuperuser

# 5. Detener servicios
docker compose down
```

### Variables de Entorno

| Variable | Descripción | Default |
|---|---|---|
| `SECRET_KEY` | Clave secreta de Django | `django-insecure-dev-key...` |
| `DEBUG` | Modo debug | `False` |
| `ALLOWED_HOSTS` | Hosts permitidos (separados por coma) | `localhost,127.0.0.1` |
| `POSTGRES_DB` | Nombre de la base de datos | (SQLite si vacío) |
| `POSTGRES_USER` | Usuario PostgreSQL | `server5k` |
| `POSTGRES_PASSWORD` | Contraseña PostgreSQL | (vacío) |
| `POSTGRES_HOST` | Host PostgreSQL | `localhost` |
| `REDIS_HOST` | Host Redis | `127.0.0.1` |
| `REDIS_PORT` | Puerto Redis | `6379` |
| `CORS_ALLOWED_ORIGINS` | Orígenes CORS | `http://localhost:3000` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes CSRF | (vacío) |
| `ENABLE_HTTPS` | Habilitar seguridad HTTPS | `False` |

---

## 🐳 Docker

### Dockerfile
- **Base**: `python:3.13-slim`
- **Gestor de paquetes**: `uv` (copiado desde imagen oficial de Astral)
- **Dependencias sistema**: `gcc`, `libpq-dev`, `curl` (healthcheck)
- **Puerto expuesto**: 8000
- **Comando**: `daphne -b 0.0.0.0 -p 8000 server.asgi:application`

### Docker Compose — Servicios

| Servicio | Imagen | Health Check | Volúmenes |
|---|---|---|---|
| `postgres` | `postgres:16-alpine` | `pg_isready` | `pgdata` |
| `redis` | `redis:7-alpine` | `redis-cli ping` | `redisdata` |
| `web` | Build local | `curl http://localhost:8000/` | `static`, `media`, `logs` |

El servicio `web` espera a que PostgreSQL y Redis estén healthy antes de iniciar. Al arrancar, ejecuta migraciones y `collectstatic` automáticamente.

---

## 📝 Notas Técnicas

### Idempotencia
Los registros de tiempo usan UUID v4 como clave primaria. Si el cliente envía el mismo UUID dos veces (por reintento de red), `bulk_create(ignore_conflicts=True)` evita duplicados sin error.

### Transacciones
El registro de tiempos usa `transaction.atomic()` con `SELECT ... FOR UPDATE` en el equipo para evitar condiciones de carrera entre jueces simultáneos.

### Competencia Única en Curso
Solo una competencia puede estar en curso a la vez. La validación se realiza tanto en el modelo (`Competencia.start()`) como en el servicio (`CompetenciaService.iniciar_competencia()`).

### Offline-First
Los registros de tiempo viajan primero por HTTP POST (no WebSocket) para mayor confiabilidad. El WebSocket se reserva exclusivamente para notificaciones del servidor hacia el cliente.

### Logging
Configurado en `settings.py` con handlers para consola y archivo (`logs/django.log`). Los loggers específicos para WebSocket usan nivel INFO, los servicios WARNING, y el root WARNING.
