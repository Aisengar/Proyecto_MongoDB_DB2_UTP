# Cine: gestión de inventario y venta de entradas
## Desarollado por
Camilo Delgado y Sandra Patricia Montoya Martínez


Aplicación de escritorio para una sala de cine. Los usuarios se registran, consultan la cartelera, eligen asientos y compran entradas. Los administradores crean películas, salas y funciones.

Proyecto final de Bases de Datos 2, Universidad Tecnológica de Pereira (UTP).

**Tecnologías:** Python, Tkinter, MongoDB Atlas, PyMongo y Pydantic.

## Funcionalidades

**Usuario**

- Registro con documento, nombre, correo y géneros favoritos.
- Ingreso con el número de documento.
- Cartelera de películas activas con sus funciones futuras, precio y asientos libres.
- Mapa de asientos que se actualiza cada 4 segundos.
- Compra con efectivo, tarjeta o transferencia, y recibo en pantalla. El pago es simulado.
- Historial de compras.

**Administrador**

- Creación, consulta, edición y eliminación de películas, salas y funciones.
- Protección de las ventas: una función con entradas vendidas no se puede eliminar ni cambiar de horario.
- Los asientos de cada función se generan a partir del tamaño de la sala.
- Acceso con doble control: rol `admin` y contraseña.

## Instalación

Necesitas Python 3.10 o superior con Tkinter (probado con Python 3.14 en macOS) y un clúster de MongoDB Atlas. El plan gratuito es suficiente.

### 1. Descargar el proyecto

```bash
git clone https://github.com/Aisengar/Proyecto_MongoDB_DB2_UTP.git
cd Proyecto_MongoDB_DB2_UTP
```

### 2. Crear el entorno e instalar dependencias

macOS o Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si falta Tkinter, instálalo con `brew install python-tk` (Homebrew) o `sudo apt install python3-tk` (Debian y Ubuntu).

### 3. Preparar MongoDB Atlas

1. Crea un clúster en [cloud.mongodb.com](https://cloud.mongodb.com).
2. Crea un usuario de base de datos con permisos de lectura y escritura.
3. Autoriza tu IP en la sección de acceso de red.
4. Copia la cadena de conexión para Python.

### 4. Configurar las variables de entorno

Copia la plantilla `env-data.txt` como `.env` en la raíz del proyecto y completa estas dos variables:

```env
MONGODB_URI="mongodb+srv://<usuario>:<contraseña>@<cluster>.mongodb.net/"
ADMIN_PASSWORD="<contraseña del panel de administración>"
```

| Variable | Uso |
|---|---|
| `MONGODB_URI` | Obligatoria. Sin ella la aplicación no arranca. |
| `ADMIN_PASSWORD` | Necesaria para abrir el panel de administración. Usa solo letras sin tildes ni ñ, números y símbolos comunes. |

La plantilla también incluye `MONGODB_USERNAME` y `MONGODB_PASSWORD`, pero el código no las usa. Si la contraseña de la URI tiene caracteres como `@` o `/`, escríbelos en formato URL (`@` es `%40`).

> No subas al repositorio un `.env` con credenciales.

## Ejecución

Ejecuta la aplicación desde la carpeta `src`:

```bash
cd src
python main.py
```

Para usar una base de datos separada (`cine_prueba_db` en lugar de `cine_db`):

```bash
python main.py --prueba
```

Las colecciones y los índices únicos se crean automáticamente.

## Primer uso

La base de datos empieza vacía. Para tener una cartelera con funciones:

1. Pulsa **Registrarme** y crea una cuenta. Todas las cuentas nuevas tienen el rol `cliente`.
2. En Atlas, abre la colección `users` y cambia el campo `rol` de esa cuenta a `admin`.
3. Ingresa con tu documento, pulsa **Administrar** y escribe `ADMIN_PASSWORD`.
4. Crea una película activa, luego una sala y por último una función con fecha futura.
5. Vuelve a la cartelera, elige la película y la función, y pulsa **Elegir asientos**.
6. Selecciona los asientos y el método de pago, y pulsa **Comprar**.

## Administración de registros

Cada pestaña del panel tiene un formulario y una tabla. Selecciona una fila y pulsa **Editar** para cargarla en el formulario, o **Eliminar** para borrarla después de confirmar.

| Registro | Al editar | Al eliminar |
|---|---|---|
| Película | Se puede cambiar todo, incluido si está activa | Se rechaza si tiene funciones; puedes desactivarla |
| Sala | Las funciones ya creadas conservan sus asientos | Se rechaza si tiene funciones |
| Función | Horario y precio; con ventas, solo el precio | Se rechaza si tiene entradas vendidas |

## Arquitectura

```mermaid
flowchart LR
    GUI["Interfaz<br/>gui/app.py"] --> S["Lógica de negocio<br/>services/cine_service.py"]
    S --> M["Validación<br/>models/"]
    S --> C["Acceso a datos<br/>connection/db/mongo_atlas.py"]
    C --> DB[("MongoDB Atlas")]
```

```text
src/
├── main.py                  Punto de entrada
├── gui/app.py               Pantallas de Tkinter
├── services/cine_service.py Registro, consultas y compras
├── models/                  Modelos de Pydantic
├── connection/db/           Variables de entorno y operaciones CRUD
└── utils/enum/              Métodos de pago y estados de compra
```

## Modelo de datos

Los modelos conceptual, lógico y físico, con sus diagramas y el diccionario de datos, están en [docs/modelo-de-datos.md](docs/modelo-de-datos.md). Este es el resumen de las colecciones:

| Colección | Campos | Índice único |
|---|---|---|
| `users` | `documento`, `rol`, `nombre`, `correo_electronico`, `preferencias_peliculas`, `fecha_registro`, `historial_compras` | `documento`; `correo_electronico` |
| `movies` | `nombre`, `genero`, `duracion`, `descripcion`, `activa` | `nombre` |
| `auditorium` | `nombre`, `fila`, `columna` | `nombre` |
| `functions` | `pelicula_id`, `auditorium_id`, `horario`, `precio`, `capacidad`, `asientos_ocupados`, `asientos_disponibles` | `auditorium_id` + `horario` |
| `transaction` | `usuario_id`, `funcion_id`, `asientos`, `total`, `metodo_pago`, `estado`, `fecha` | Ninguno |

Los asientos se guardan dentro de cada función, así que una sola lectura basta para dibujar el mapa. Las películas, salas y compras se relacionan por su identificador.

## Cómo se evita vender un asiento dos veces

La reserva comprueba y modifica los asientos en una sola operación atómica de MongoDB:

```python
update_one(
    {"_id": funcion_id, "asientos_disponibles": {"$all": asientos}},
    {"$addToSet": {"asientos_ocupados": {"$each": asientos}},
     "$pull": {"asientos_disponibles": {"$in": asientos}}},
)
```

Si otra persona ya compró alguno de los asientos, el filtro no coincide y no se modifica nada. Si la reserva funciona pero falla el registro de la transacción, el servicio libera los asientos.

## Limitaciones conocidas

- Al editar una función solo se cambian el horario y el precio. Para cambiar la película o la sala hay que crear otra.
- El ingreso de clientes solo pide el documento, sin contraseña.
- El pago es simulado: no hay conexión con una pasarela.
- Una sala no admite dos funciones a la misma hora exacta, pero no se detectan cruces según la duración de la película.
- Las preferencias se guardan, pero aún no se usan para recomendar películas.

## Solución de problemas

| Problema | Solución |
|---|---|
| `MONGODB_URI no encontrada` | Revisa que `.env` esté en la raíz y que la variable tenga valor. |
| `No module named 'services'` | Ejecuta `python main.py` desde `src`. |
| La ventana tarda en abrir o no encuentra usuarios existentes | Revisa en la consola si falló la conexión, y que tu IP esté autorizada en Atlas. |
| `CERTIFICATE_VERIFY_FAILED` en macOS | Ejecuta `Install Certificates.command`, incluido con Python de python.org, o `pip install certifi`. |
| `Falta ADMIN_PASSWORD` | Agrégala a `.env` y reinicia la aplicación. |
| No aparece el botón **Administrar** | Cambia el `rol` a `admin` en Atlas y vuelve a iniciar sesión. |
| La película no muestra funciones | Crea una función con fecha futura. |

Los detalles de los errores se muestran en la consola.

## Autoría

Sandra y Camilo Delgado, Universidad Tecnológica de Pereira.
