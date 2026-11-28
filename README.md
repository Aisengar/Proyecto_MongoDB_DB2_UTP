<<<<<<< HEAD
<<<<<<< HEAD
=======
>>>>>>> 803832e (feat: añadiendo requirement.txt actualizado y Readme.md)
# 🎬 Cine — Sistema de venta de entradas

Aplicación de escritorio para gestionar una cartelera de cine y vender entradas con selección de asientos. Está hecha en **Python**, con interfaz gráfica en **Tkinter**, validación de datos con **Pydantic** y persistencia en **MongoDB Atlas**.

## Características

- Registro e ingreso de usuarios por número de documento.
- Cartelera con las películas activas y sus funciones futuras.
- Mapa de asientos con colores (libre / seleccionado / ocupado) que se **refresca automáticamente cada 4 segundos**, de modo que se ve en casi tiempo real lo que compran otros usuarios.
- Compra con método de pago (Efectivo, Tarjeta o Transferencia) y recibo al finalizar.
- Historial de compras por usuario.
- Panel de administración para crear películas, auditorios (salas) y programar funciones.
- Reserva de asientos **atómica**: si dos personas intentan comprar el mismo asiento a la vez, solo una lo consigue.
- Modo de prueba que usa una base de datos separada (`cine_prueba_db`).

---

## Requisitos previos

| Requisito | Detalle |
|---|---|
| **Python** | 3.10 o superior (el código usa la sintaxis `dict \| None`) |
| **Tkinter** | Viene incluido con Python en Windows y macOS. En Linux hay que instalarlo aparte (ver más abajo) |
| **MongoDB Atlas** | Un clúster (el plan gratuito M0 sirve) y su cadena de conexión |
| **Conexión a internet** | Para llegar al clúster de Atlas |

### Instalar Tkinter en Linux

```bash
# Debian / Ubuntu
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter
```

Para comprobar que funciona: `python3 -m tkinter` debería abrir una ventanita de prueba.

En **Windows** y en **macOS** (instalador de python.org) ya viene incluido. En macOS con Homebrew: `brew install python-tk`. Más detalles en la sección *Diferencias entre Windows y macOS*.

---

## Diferencias entre Windows y macOS

El código es Python puro y no tiene nada específico de un sistema operativo, así que corre igual en ambos. Lo que cambia son los comandos y algunos detalles de instalación.

| Tema | Windows | macOS |
|---|---|---|
| **Comando de Python** | `python` o `py` | `python3` (`python` puede no existir fuera del venv) |
| **Comando de pip** | `pip` | `pip3`, o mejor `python3 -m pip` |
| **Crear el entorno virtual** | `python -m venv .venv` | `python3 -m venv .venv` |
| **Activar el entorno virtual** | `.venv\Scripts\Activate.ps1` (PowerShell) o `.venv\Scripts\activate.bat` (CMD) | `source .venv/bin/activate` |
| **Ejecutar la app** | `python main.py` | `python3 main.py` (con el venv activo, `python` también funciona) |
| **Tkinter** | Incluido en el instalador de python.org | Incluido en el instalador de python.org; con Homebrew: `brew install python-tk` |
| **Ver archivos ocultos (`.env`)** | Activar "Extensiones de nombre de archivo" en el Explorador | `Cmd + Shift + .` en Finder |

### Detalles a tener en cuenta

1. **Python 3.10 o superior.** El código usa `dict | None`. El Python que trae macOS de fábrica suele ser más antiguo: instala uno desde [python.org](https://www.python.org/downloads/). En Windows, marca **"Add python.exe to PATH"** durante la instalación.
2. **Tkinter en macOS.** Usa el instalador de python.org. Si instalaste Python con Homebrew, ejecuta `brew install python-tk`. El Python del sistema trae un Tk antiguo que se ve mal o puede fallar.
3. **Certificados SSL en macOS.** Con el Python de python.org, la conexión a Atlas puede fallar con `SSL: CERTIFICATE_VERIFY_FAILED`. Hay dos arreglos:
   - Abre `Applications/Python 3.x/` y ejecuta **`Install Certificates.command`**.
   - O instala `certifi` (`pip install certifi`), que pymongo usa automáticamente. Ya viene en el `requirements.txt` de este README.
4. **Activar el venv en PowerShell (Windows).** Si bloquea el script, ejecuta una sola vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
5. **El archivo `.env` en Windows.** El Bloc de notas suele guardarlo como `.env.txt`. Revisa el nombre real (con las extensiones visibles) o créalo desde VS Code.
6. **Redes que bloquean DNS SRV.** En redes de universidad o empresa, a veces falla `mongodb+srv://`. Prueba desde otra red (por ejemplo, un hotspot del celular) o usa en Atlas la cadena de conexión en formato estándar `mongodb://`.
7. **Rutas y comandos.** Ejecuta siempre desde `src/`. En Windows las rutas usan `\` y en macOS `/`, pero no tienes que cambiar nada en el código.

La interfaz se ve algo distinta en cada sistema porque `ttk` usa el estilo nativo, pero funciona igual.

---

## Estructura del proyecto

El código se ejecuta **desde la carpeta `src/`**, porque los imports son relativos a esa carpeta (`from services...`, `from models...`, etc.).

```
proyecto/
├── .env                      # ← lo creas tú (NO se sube a Git)
├── .gitignore
├── requirements.txt
├── README.md
└── src/
    ├── main.py               # Punto de entrada
    ├── gui/
    │   └── app.py            # Interfaz Tkinter (login, cartelera, asientos, admin...)
    ├── services/
    │   └── cine_service.py   # Lógica de negocio (crear, consultar, comprar)
    ├── connection/
    │   └── db/
    │       ├── env_conect.py # Lee MONGODB_URI desde .env
    │       └── mongo_atlas.py# Clase MongoCrud (envoltorio de pymongo)
    ├── models/
    │   ├── init.py           # Reexporta todos los modelos
    │   ├── users.py
    │   ├── movies.py
    │   ├── funciones.py
    │   ├── auditorium.py
    │   └── transactions.py
    └── utils/
        └── enum/
            ├── metodoPago.py
            └── estadoCmpra.py
```

> 💡 **Importante:** el archivo `models/init.py` se llama `init.py` (sin guiones bajos) y se importa como `models.init`. Funciona tal cual en Python 3.3+ sin necesidad de `__init__.py`. Si prefieres el estilo clásico, puedes crear archivos `__init__.py` vacíos en cada carpeta, pero no es obligatorio.

---

## Instalación paso a paso

### 1. Clonar o copiar el proyecto

```bash
git clone https://github.com/Aisengar/Proyecto_MongoDB_DB2_UTP.git
cd Proyecto_MongoDB_DB2_UTP
```

### 2. Crear y activar un entorno virtual

```bash
# Crear
python -m venv .venv

# Activar en Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Activar en Windows (CMD)
.venv\Scripts\activate.bat

# Activar en macOS / Linux
source .venv/bin/activate
```

> Si en Windows PowerShell te bloquea la activación, ejecuta una vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3. Instalar las dependencias

Crea un archivo `requirements.txt` en la raíz con este contenido:

```txt
annotated-types==0.8.0
dnspython==2.9.2
email-validator==2.4.0
idna==3.20
iniconfig==2.3.1
mongomock==4.3.0
packaging==26.3
pluggy==1.7.0
pydantic==2.14.3
pydantic_core==2.50.4
Pygments==2.21.0
pymongo==4.20.0
pytest==9.2.0
python-dotenv==1.2.4
pytz==2026.6
sentinels==1.1.1
typing-inspection==0.4.5
typing_extensions==4.16.0
```

Y luego instala:

```bash
pip install -r requirements.txt
```

**¿Para qué sirve cada una?**

| Paquete | Uso en el proyecto |
|---|---|
| `pymongo[srv]` | Conexión a MongoDB Atlas. El extra `srv` instala `dnspython`, necesario para las URIs `mongodb+srv://`. También incluye el módulo `bson` (`ObjectId`) |
| `python-dotenv` | Carga las variables del archivo `.env` |
| `pydantic[email]` | Validación de modelos. El extra `email` instala `email-validator`, **obligatorio** porque `User` usa `EmailStr` |
| `certifi` | Certificados SSL actualizados. Evita el error `CERTIFICATE_VERIFY_FAILED` en macOS |

---

## Configurar la base de datos en MongoDB Atlas (paso a paso)

Este proceso es **igual en Windows y macOS**, porque se hace desde el navegador. La interfaz de Atlas cambia de vez en cuando, así que los nombres de los menús pueden variar un poco.

### Paso 1 — Crear la cuenta

Entra a [cloud.mongodb.com](https://cloud.mongodb.com) y regístrate (con Google o con correo). Verifica el correo si te lo piden.

### Paso 2 — Crear organización y proyecto

Si Atlas te lo pide, crea una organización y un proyecto con el nombre que quieras (por ejemplo, `Cine`).

### Paso 3 — Crear el clúster gratuito

1. Haz clic en **Create** o **Build a Database**.
2. Elige el plan **M0 (Free)**.
3. Elige un proveedor (AWS, Google Cloud o Azure) y una región cercana. Para Colombia funcionan bien las de Estados Unidos o São Paulo.
4. Ponle un nombre al clúster (por ejemplo, `Cluster0`) y haz clic en **Create**. Tarda unos minutos.

### Paso 4 — Crear el usuario de la base de datos

1. Ve a **Security → Database Access → Add New Database User**.
2. Elige autenticación por **Password** y escribe un usuario (por ejemplo, `cine_user`).
3. Usa una contraseña **sin caracteres especiales** (solo letras y números) para evitar problemas en la URI. Si usas "Autogenerate", cópiala antes de cerrar la ventana.
4. En permisos elige **Read and write to any database** (`readWriteAnyDatabase`) y guarda con **Add User**.

### Paso 5 — Permitir tu IP

1. Ve a **Security → Network Access → Add IP Address**.
2. Elige **Add Current IP Address** para que solo entre tu equipo.
3. Para pruebas rápidas, o si compartes el proyecto con otras personas, puedes usar `0.0.0.0/0` (*Allow access from anywhere*). Es menos seguro: no lo dejes así en producción.

> Si tu IP cambia (casa, universidad, datos móviles), tendrás que agregar la nueva. Sin este paso la app falla con un timeout aunque la URI sea correcta.

### Paso 6 — Obtener la cadena de conexión

1. Ve a **Database** (o **Clusters**) y haz clic en **Connect** en tu clúster.
2. Elige **Drivers** y **Python** como lenguaje.
3. Copia la URI, que se ve así:
   ```
   mongodb+srv://cine_user:<db_password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0
   ```
4. Reemplaza `<db_password>` por tu contraseña real, quitando también los símbolos `<` y `>`.

> ⚠️ Si la contraseña tiene caracteres especiales (`@`, `:`, `/`, `#`, `?`...), debes codificarlos en formato URL (por ejemplo, `@` → `%40`).

### Paso 7 — Guardar la URI en el `.env`

Sigue la siguiente sección, **Configurar el archivo `.env`**.

### Paso 8 — Probar la conexión

Hazlo después de crear el `.env`. Mira la sección **Probar la conexión** más abajo.

### Paso 9 — Dejar que la app cree las colecciones

No tienes que crear bases de datos ni colecciones a mano. Al ejecutar `python main.py`, `CineService` crea las colecciones y los índices únicos automáticamente (ver la sección **Ejecutar la aplicación**).

### Paso 10 — Verificar los datos en Atlas

En **Database → Browse Collections** verás `cine_db` con `users`, `movies`, `auditorium`, `functions` y, tras la primera compra, `transaction`. Desde ahí puedes revisar lo que crea la app y borrar documentos de prueba.

### Si trabajas en equipo

- O comparten el mismo clúster y cada persona agrega su IP en **Network Access** (o usan `0.0.0.0/0` solo para pruebas).
- O cada persona crea su propio clúster gratuito con su propio `.env`.
- Para pruebas usen `python main.py --prueba`, así no ensucian los datos reales.

### Seguridad

Nunca subas el `.env` a GitHub. Si la contraseña se filtra, cámbiala en **Database Access → Edit**.

---

## Configurar el archivo `.env`

Crea un archivo llamado `.env` en la **raíz del proyecto** (junto a `requirements.txt`):

```env
MONGODB_URI=mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
```

Si la variable no existe, la aplicación se detiene con el mensaje:

```
ValueError: Error: MONGODB_URI no encontrada en el archivo .env
```

> `load_dotenv()` busca el `.env` subiendo por las carpetas desde donde se ejecuta el script, así que funciona aunque lo corras desde `src/`. Si por algún motivo no lo encuentra, copia el `.env` dentro de `src/`.

### Probar la conexión

Desde la carpeta `src/`, con el entorno virtual activo, ejecuta en la terminal (en una sola línea):

```bash
python -c "from connection.db.mongo_atlas import MongoCrud; from connection.db.env_conect import MONGODB_URI; MongoCrud(MONGODB_URI, 'cine_db', 'users').check_connection()"
```

En macOS, si no tienes el venv activo, usa `python3` en lugar de `python`.

Si todo está bien, verás `Conexión con MongoDB Atlas exitosa.` Si falla, revisa la sección **Solución de problemas**.

### Nota sobre el archivo `.env` según el sistema

- **Windows:** verifica que el archivo no se haya guardado como `.env.txt`.
- **macOS:** los archivos que empiezan con punto están ocultos en Finder; usa `Cmd + Shift + .` para verlos.
- En ambos casos, escribe la línea sin comillas y sin espacios alrededor del `=`.

### `.gitignore` recomendado

**Nunca subas tus credenciales a un repositorio.** Agrega esto a `.gitignore`:

```gitignore
.env
.venv/
__pycache__/
*.pyc
```

---

## Ejecutar la aplicación

Desde la carpeta `src/`:

```bash
cd src

# Modo normal  → usa la base de datos "cine_db"
python main.py

# Modo prueba  → usa la base de datos "cine_prueba_db"
python main.py --prueba
```

> En macOS usa `python3 main.py` si el entorno virtual no está activo.

Al iniciar, el servicio crea automáticamente la base de datos, las colecciones y los **índices únicos** (no necesitas crear nada a mano en Atlas):

| Colección | Índice único |
|---|---|
| `users` | `documento` |
| `movies` | `nombre` |
| `auditorium` | `nombre` |
| `functions` | `auditorium_id` + `horario` (una sala no puede tener dos funciones a la misma hora) |
| `transaction` | — |

---

## Primer uso: cargar datos de demo

La base de datos arranca **vacía**, así que la cartelera aparecerá sin películas. Sigue este orden desde la pantalla de inicio, botón **Administración**:

### 1. Crear una película (pestaña “1. Crear Película”)

- Nombre, género, duración (minutos), descripción.
- Deja marcada **“Película activa en cartelera”**; si no, no aparecerá a los usuarios.

### 2. Crear un auditorio (pestaña “2. Crear Auditorio”)

- Nombre de la sala, filas (1 a 26, que corresponden a las letras A–Z) y columnas.
- Ejemplo: 5 filas × 8 columnas = 40 asientos (A1 … E8).

### 3. Programar una función (pestaña “3. Crear Función”)

- Elige película y auditorio.
- Fecha en formato `DD/MM/AAAA` y hora en formato 24 h `HH:MM`.
- Precio como número entero mayor que 0 (por ejemplo `15000`).
- **La fecha debe ser futura**: la cartelera solo muestra funciones con horario posterior al momento actual.
- Los asientos se generan automáticamente a partir del tamaño del auditorio.

### 4. Registrar un usuario

Vuelve al inicio → **Registrarme** y completa documento, nombre, correo electrónico y (opcional) géneros favoritos separados por coma.

### 5. Comprar una entrada

1. Ingresa con tu documento.
2. Elige una película y una función (doble clic o botón **Elegir asientos**).
3. Haz clic en los asientos que quieras (se pintan de verde).
4. Elige el método de pago y pulsa **Comprar**.
5. Verás el recibo; la compra queda en **Mi historial**.

---

## Cómo funciona por dentro

### Arquitectura

```
GUI (Tkinter)  →  CineService  →  MongoCrud  →  MongoDB Atlas
   app.py        (lógica)        (pymongo)
                     ↓
              Modelos Pydantic (validación)
```

- **`gui/app.py`**: pantallas como `Frame`s intercambiables (`LoginFrame`, `RegistroFrame`, `CarteleraFrame`, `AsientosFrame`, `ReciboFrame`, `HistorialFrame`, `AdminFrame`). La GUI solo habla con `CineService`, nunca con la base de datos directamente.
- **`services/cine_service.py`**: valida con Pydantic, comprueba duplicados, genera asientos y procesa compras. Devuelve los `_id` como `str` para que la GUI no dependa de `ObjectId`.
- **`connection/db/mongo_atlas.py`**: clase `MongoCrud`, con un cliente `MongoClient` compartido entre todas las colecciones (patrón singleton a nivel de clase).

### Flujo de una compra

1. Se eliminan asientos repetidos y se verifica que existan el usuario y la función.
2. El **total lo calcula el servidor** (`precio × cantidad de asientos`), no la GUI.
3. Se valida la transacción con Pydantic.
4. **Reserva atómica**: un único `update_one` con filtro `asientos_disponibles: {$all: asientos}`. Si otro usuario se llevó alguno, el filtro no coincide y no se modifica nada.
5. Se inserta la transacción. Si falla, se **liberan** los asientos (compensación manual).
6. Se agrega el id de la transacción al `historial_compras` del usuario.
7. Se devuelve el recibo a la GUI.

### Modelo de datos

| Colección | Campos principales |
|---|---|
| **users** | `documento`, `nombre`, `correo_electronico`, `preferencias_peliculas`, `fecha_registro`, `historial_compras` |
| **movies** | `nombre`, `genero`, `duracion`, `descripcion`, `activa` |
| **auditorium** | `nombre`, `fila` (1–26), `columna` (≥1) |
| **functions** | `pelicula_id`, `auditorium_id`, `horario`, `precio`, `capacidad`, `asientos_ocupados`, `asientos_disponibles` |
| **transaction** | `usuario_id`, `funcion_id`, `asientos`, `total`, `metodo_pago`, `estado`, `fecha` |

Los asientos de una función son una “foto” del auditorio al momento de crearla: si luego se edita la sala, las funciones ya creadas no cambian.

---

## Solución de problemas

| Problema | Causa probable y solución |
|---|---|
| `ValueError: ... MONGODB_URI no encontrada` | No existe el `.env`, está en otra ruta o la variable se llama distinto. Revisa que diga exactamente `MONGODB_URI=` |
| `ModuleNotFoundError: No module named 'services'` (o `gui`, `models`...) | Estás ejecutando desde la carpeta equivocada. Haz `cd src` y luego `python main.py` |
| `ModuleNotFoundError: No module named 'dotenv'` / `pymongo` / `pydantic` | No instalaste las dependencias o el entorno virtual no está activo |
| `ImportError: email-validator is not installed` | Instala `pip install "pydantic[email]"` |
| `ModuleNotFoundError: No module named 'tkinter'` | En Linux: `sudo apt install python3-tk` |
| `ServerSelectionTimeoutError` / timeout al conectar | Tu IP no está en la lista de **Network Access** de Atlas, o no tienes internet |
| `Authentication failed` | Usuario o contraseña incorrectos en la URI, o caracteres especiales sin codificar |
| `dnspython` / error de resolución `_mongodb._tcp...` | Instala `pymongo[srv]` (o `pip install dnspython`) |
| `SSL: CERTIFICATE_VERIFY_FAILED` (sobre todo en macOS) | Ejecuta `Install Certificates.command` de la carpeta de Python, o instala `certifi` |
| Falla `mongodb+srv://` solo en ciertas redes | La red (universidad, empresa) bloquea DNS SRV. Prueba con otra red o usa la URI estándar `mongodb://` de Atlas |
| `python: command not found` (macOS) | Usa `python3` y `pip3`, o activa el entorno virtual |
| PowerShell no deja activar el venv (Windows) | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| La cartelera sale vacía | Falta crear película **activa** + auditorio + una función con **fecha futura** (ver “Primer uso”) |
| “No se pudo crear la función” | La sala ya tiene otra función en ese mismo horario, o la película/auditorio no existen |
| “No se pudo registrar” | Correo con formato inválido o documento ya registrado (el motivo exacto se imprime en la consola) |

> Los mensajes de error detallados (validaciones, duplicados, fallos de Mongo) se imprimen en la **consola** donde ejecutaste `python main.py`. Si algo falla sin explicación en la ventana, mira ahí primero.

---

## Notas y limitaciones conocidas

- **Sin autenticación real**: el ingreso es solo por número de documento (sin contraseña) y el botón **Administración** es accesible para cualquiera. Es adecuado para un proyecto académico o de demostración, no para producción.
- **Sin transacciones multi-documento de MongoDB**: la consistencia de la compra se logra con una reserva atómica más compensación manual. Si la aplicación se cae justo entre la reserva y el registro de la transacción, podrían quedar asientos ocupados sin compra asociada.
- El pago es **simulado**: no se integra con ninguna pasarela y toda compra se registra como `pagada`.
- Los precios son enteros, sin decimales.

---

## Licencia

<<<<<<< HEAD
UTP.
=======
# Proyecto_MongoDB_DB2_UTP
# cd commit)
=======
UTP.
>>>>>>> 803832e (feat: añadiendo requirement.txt actualizado y Readme.md)
