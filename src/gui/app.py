"""GUI del cine (Tkinter)."""
import hmac
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

from utils.enum.metodoPago import MetodoPago
from connection.db.env_conect import ADMIN_PASSWORD

FUENTE = ("Segoe UI", 10)
TITULO = ("Segoe UI", 16, "bold")
COLOR_FONDO = "#f4f5f7"
COLOR_PRIMARIO = "#1f3a5f"
COLOR_PRIMARIO_HOVER = "#2d5286"
COLOR_LIBRE = "#e8f5e9"
COLOR_SELECCION = "#4caf50"
COLOR_OCUPADO = "#e57373"


def clave_asiento(asiento: str):
    """Orden natural: A1, A2, A10 (y no A1, A10, A2)."""
    return (asiento[0], int(asiento[1:]))


def fmt_fecha(fecha: datetime) -> str:
    return fecha.strftime("%d/%m/%Y %H:%M")


def aplicar_estilo(root):
    """Tema único para toda la app (los widgets ttk lo heredan automáticamente)."""
    st = ttk.Style(root)
    st.theme_use("clam")
    root.configure(bg=COLOR_FONDO)
    st.configure(".", font=FUENTE, background=COLOR_FONDO)
    st.configure("TLabelframe", background=COLOR_FONDO)
    st.configure("TLabelframe.Label", background=COLOR_FONDO, foreground=COLOR_PRIMARIO,
                 font=("Segoe UI", 10, "bold"))
    st.configure("Titulo.TLabel", font=TITULO, foreground=COLOR_PRIMARIO)
    st.configure("Card.TFrame", background="white", relief="solid", borderwidth=1)
    st.configure("Card.TLabel", background="white")
    st.configure("TButton", padding=(12, 6))
    st.configure("Accent.TButton", background=COLOR_PRIMARIO, foreground="white",
                 padding=(12, 8), font=("Segoe UI", 10, "bold"))
    st.map("Accent.TButton",
           background=[("disabled", "#9aa5b5"), ("active", COLOR_PRIMARIO_HOVER)],
           foreground=[("disabled", "white")])
    st.configure("Treeview", rowheight=28, font=FUENTE)
    st.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=6)
    st.map("Treeview", background=[("selected", COLOR_PRIMARIO)],
           foreground=[("selected", "white")])


class App(tk.Tk):
    def __init__(self, svc):
        super().__init__()
        self.title("Cine")
        self.minsize(780, 520)
        aplicar_estilo(self)
        ancho, alto = 900, 600
        x = (self.winfo_screenwidth() - ancho) // 2
        y = (self.winfo_screenheight() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.svc = svc
        self.usuario = None          # dict del usuario logueado (con _id en str)
        self._frame = None
        self.contenedor = ttk.Frame(self)
        self.contenedor.pack(fill="both", expand=True)
        self.show(LoginFrame)

    def show(self, frame_class, **kwargs):
        if self._frame is not None:
            if hasattr(self._frame, "on_leave"):
                self._frame.on_leave()   # p. ej. cancelar el auto-refresco
            self._frame.destroy()
        self._frame = frame_class(self.contenedor, self, **kwargs)
        self._frame.pack(fill="both", expand=True)

    def cerrar_sesion(self):
        self.usuario = None
        self.show(LoginFrame)

    def es_admin(self) -> bool:
        # Usuarios creados antes de existir el campo "rol" no lo tienen -> cliente
        return bool(self.usuario) and self.usuario.get("rol", "cliente") == "admin"

    def abrir_admin(self):
        """Solo entra un usuario con rol admin que además conozca la contraseña."""
        if not self.es_admin():
            messagebox.showerror("Acceso denegado", "No tienes permisos de administrador.")
            return
        if not ADMIN_PASSWORD:
            messagebox.showerror("Configuración", "Falta ADMIN_PASSWORD en el archivo .env")
            return
        clave = simpledialog.askstring("Administración", "Contraseña de administrador:",
                                       show="*", parent=self)
        if clave is None:
            return
        if not hmac.compare_digest(clave, ADMIN_PASSWORD):
            messagebox.showerror("Acceso denegado", "Contraseña incorrecta.")
            return
        self.show(AdminFrame)


# ---------------------------------------------------------------- LOGIN / REGISTRO
class LoginFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        # Tarjeta centrada, sin botón de administración (el admin entra tras iniciar sesión)
        card = ttk.Frame(self, style="Card.TFrame", padding=40)
        card.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(card, text="🎬 Cine", font=("Segoe UI", 28, "bold"),
                  foreground=COLOR_PRIMARIO, style="Card.TLabel").pack(pady=(0, 4))
        ttk.Label(card, text="Inicia sesión para comprar tus entradas",
                  style="Card.TLabel", foreground="#666").pack(pady=(0, 20))
        ttk.Label(card, text="Documento", style="Card.TLabel").pack(anchor="w")
        self.doc = ttk.Entry(card, width=32)
        self.doc.pack(pady=(4, 16), ipady=3)
        self.doc.focus()
        self.doc.bind("<Return>", lambda e: self.ingresar())
        ttk.Button(card, text="Ingresar", style="Accent.TButton",
                   command=self.ingresar).pack(fill="x")
        ttk.Button(card, text="Registrarme",
                   command=lambda: app.show(RegistroFrame)).pack(fill="x", pady=(8, 0))

    def ingresar(self):
        documento = self.doc.get().strip()
        if not documento:
            messagebox.showwarning("Falta el documento", "Escribe tu documento.")
            return
        usuario = self.app.svc.buscar_usuario_por_documento(documento)
        if usuario is None:
            messagebox.showinfo("No encontrado", "No hay un usuario con ese documento. Puedes registrarte.")
            return
        self.app.usuario = usuario
        self.app.show(CarteleraFrame)


class RegistroFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=40)
        self.app = app
        ttk.Label(self, text="Registro", style="Titulo.TLabel").pack(pady=(30, 15))
        self.campos = {}
        for clave, etiqueta in [("documento", "Documento"), ("nombre", "Nombre"),
                                ("correo", "Correo electrónico"),
                                ("preferencias", "Géneros favoritos (separados por coma)")]:
            ttk.Label(self, text=etiqueta).pack()
            entrada = ttk.Entry(self, width=40)
            entrada.pack(pady=4)
            self.campos[clave] = entrada
        ttk.Button(self, text="Crear cuenta", style="Accent.TButton", command=self.guardar).pack(pady=(12, 4))
        ttk.Button(self, text="Volver", command=lambda: app.show(LoginFrame)).pack()

    def guardar(self):
        v = {k: e.get().strip() for k, e in self.campos.items()}
        if not (v["documento"] and v["nombre"] and v["correo"]):
            messagebox.showwarning("Faltan datos", "Documento, nombre y correo son obligatorios.")
            return
        preferencias = [p.strip() for p in v["preferencias"].split(",") if p.strip()]
        ok = self.app.svc.user_creation({
            "documento": v["documento"],
            "nombre": v["nombre"],
            "correo_electronico": v["correo"],
            "preferencias_peliculas": preferencias,
            "fecha_registro": datetime.now(),
        })
        if ok:
            messagebox.showinfo("Listo", "Cuenta creada. Ya puedes ingresar.")
            self.app.show(LoginFrame)
        else:
            # El servicio imprime el motivo exacto en consola; aquí damos un mensaje genérico
            messagebox.showerror("No se pudo registrar",
                                 "Revisa el correo o puede que ese documento ya esté registrado.")


# ---------------------------------------------------------------- CARTELERA
class CarteleraFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=15)
        self.app = app
        self.peliculas = app.svc.peliculas_activas()
        self.funciones = {}   # _id de función -> dict

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text=f"Hola, {app.usuario['nombre']}", style="Titulo.TLabel").pack(side="left")
        ttk.Button(top, text="Cerrar sesión", command=app.cerrar_sesion).pack(side="right")
        ttk.Button(top, text="Mi historial",
                   command=lambda: app.show(HistorialFrame)).pack(side="right", padx=8)
        if app.es_admin():   # los clientes ni siquiera ven este botón
            ttk.Button(top, text="Administrar", command=app.abrir_admin).pack(side="right")

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True, pady=12)

        izq = ttk.LabelFrame(cuerpo, text="Cartelera", padding=8)
        izq.pack(side="left", fill="y")
        # exportselection=False: si no, la selección se pierde al hacer clic en otro widget
        self.lista = tk.Listbox(izq, width=32, height=14, exportselection=False)
        self.lista.pack()
        self.lbl_desc = ttk.Label(izq, wraplength=250, justify="left")
        self.lbl_desc.pack(pady=(8, 0), anchor="w")
        for p in self.peliculas:
            self.lista.insert("end", f"{p['nombre']}  ({p['duracion']} min)")
        self.lista.bind("<<ListboxSelect>>", self.al_elegir_pelicula)

        der = ttk.LabelFrame(cuerpo, text="Funciones", padding=8)
        der.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.tabla = ttk.Treeview(der, columns=("horario", "precio", "libres"),
                                  show="headings", selectmode="browse")
        for col, texto, ancho in [("horario", "Horario", 160), ("precio", "Precio", 90),
                                  ("libres", "Asientos libres", 110)]:
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda e: self.elegir())
        ttk.Button(der, text="Elegir asientos", style="Accent.TButton", command=self.elegir).pack(anchor="e", pady=(8, 0))

        if not self.peliculas:
            self.lbl_desc.config(text="No hay películas en cartelera. Ejecuta seed.py para cargar datos de demo.")

    def al_elegir_pelicula(self, _evento=None):
        seleccion = self.lista.curselection()
        if not seleccion:
            return
        self.pelicula = self.peliculas[seleccion[0]]
        self.lbl_desc.config(text=f"{self.pelicula['genero']}\n\n{self.pelicula['descripcion']}")
        self.tabla.delete(*self.tabla.get_children())
        self.funciones = {}
        for f in self.app.svc.funciones_por_pelicula(self.pelicula["_id"]):
            self.funciones[f["_id"]] = f
            self.tabla.insert("", "end", iid=f["_id"], values=(
                fmt_fecha(f["horario"]), f"${f['precio']:,}",
                f"{len(f['asientos_disponibles'])} / {f['capacidad']}"))

    def elegir(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Elige una función", "Selecciona una película y una función.")
            return
        self.app.show(AsientosFrame, funcion_id=seleccion[0], titulo=self.pelicula["nombre"])


#ASIENTOS
class AsientosFrame(ttk.Frame):
    REFRESCO_MS = 4000   # cada cuánto se vuelve a leer la función ("tiempo real")

    def __init__(self, parent, app, funcion_id, titulo):
        super().__init__(parent, padding=15)
        self.app = app
        self.funcion_id = funcion_id
        self.seleccion = set()
        self.celdas = {}
        self._job = None

        self.funcion = app.svc.obtener_funcion(funcion_id)
        if self.funcion is None:
            messagebox.showerror("Error", "La función ya no existe.")
            self.after(0, lambda: app.show(CarteleraFrame))
            return

        ttk.Label(self, text=titulo, style="Titulo.TLabel").pack()
        ttk.Label(self, text=f"{fmt_fecha(self.funcion['horario'])}  |  "
                             f"${self.funcion['precio']:,} por asiento").pack()
        ttk.Label(self, text="—————  PANTALLA  —————").pack(pady=(10, 6))

        self.rejilla = ttk.Frame(self)
        self.rejilla.pack()
        self._construir_rejilla()

        leyenda = ttk.Frame(self)
        leyenda.pack(pady=8)
        for color, texto in [(COLOR_LIBRE, "Libre"), (COLOR_SELECCION, "Tu selección"),
                             (COLOR_OCUPADO, "Ocupado")]:
            tk.Label(leyenda, bg=color, width=2, relief="ridge").pack(side="left", padx=(8, 2))
            ttk.Label(leyenda, text=texto).pack(side="left")

        self.lbl_aviso = ttk.Label(self, text="", foreground="#b71c1c")
        self.lbl_aviso.pack()
        self.lbl_total = ttk.Label(self, text="", font=("Helvetica", 12, "bold"))
        self.lbl_total.pack(pady=4)

        fila = ttk.Frame(self)
        fila.pack(pady=6)
        ttk.Label(fila, text="Método de pago:").pack(side="left")
        self.metodo = ttk.Combobox(fila, values=[m.value for m in MetodoPago],
                                   state="readonly", width=15)
        self.metodo.current(0)
        self.metodo.pack(side="left", padx=8)
        self.btn_comprar = ttk.Button(fila, text="Comprar", style="Accent.TButton", command=self.comprar)
        self.btn_comprar.pack(side="left", padx=8)
        ttk.Button(fila, text="Volver", command=lambda: app.show(CarteleraFrame)).pack(side="left")

        self._pintar()
        self._job = self.after(self.REFRESCO_MS, self._tick)

    def _construir_rejilla(self):
        # La lista de asientos de una función no cambia (solo cambia su estado),
        # así que los widgets se crean UNA vez y luego solo se recolorean.
        todos = self.funcion["asientos_disponibles"] + self.funcion["asientos_ocupados"]
        for asiento in sorted(todos, key=clave_asiento):
            fila = ord(asiento[0]) - 65
            col = int(asiento[1:]) - 1
            lbl = tk.Label(self.rejilla, text=asiento, width=4, height=2,
                           relief="raised", borderwidth=2, cursor="hand2")
            lbl.grid(row=fila, column=col, padx=3, pady=3)
            lbl.bind("<Button-1>", lambda e, a=asiento: self._alternar(a))
            self.celdas[asiento] = lbl

    def _alternar(self, asiento):
        if asiento not in self.funcion["asientos_disponibles"]:
            return
        self.seleccion ^= {asiento}   # si está lo quita, si no está lo agrega
        self._pintar()

    def _pintar(self):
        ocupados = set(self.funcion["asientos_ocupados"])
        for asiento, lbl in self.celdas.items():
            if asiento in ocupados:
                lbl.config(bg=COLOR_OCUPADO, fg="white", cursor="arrow")
            elif asiento in self.seleccion:
                lbl.config(bg=COLOR_SELECCION, fg="white", cursor="hand2")
            else:
                lbl.config(bg=COLOR_LIBRE, fg="black", cursor="hand2")
        n = len(self.seleccion)
        total = n * self.funcion["precio"]
        self.lbl_total.config(text=f"{n} asiento(s) — Total: ${total:,}" if n else "Selecciona tus asientos")
        self.btn_comprar.config(state="normal" if n else "disabled")

    def refrescar(self):
        """Vuelve a leer la función y repinta. Se usa en el auto-refresco y tras una compra fallida."""
        nueva = self.app.svc.obtener_funcion(self.funcion_id)
        if nueva is None:
            return
        self.funcion = nueva
        perdidos = self.seleccion - set(nueva["asientos_disponibles"])
        if perdidos:
            self.seleccion -= perdidos   # alguien más se los llevó
            self.lbl_aviso.config(text=f"Ya no están disponibles: {', '.join(sorted(perdidos, key=clave_asiento))}")
        self._pintar()

    def _tick(self):
        self.refrescar()
        self._job = self.after(self.REFRESCO_MS, self._tick)

    def on_leave(self):
        if self._job is not None:
            self.after_cancel(self._job)   # si no, el timer seguiría vivo con el Frame destruido
            self._job = None

    def comprar(self):
        if not self.seleccion:
            return
        recibo = self.app.svc.procesar_compra(
            self.app.usuario["_id"], self.funcion_id,
            sorted(self.seleccion, key=clave_asiento), MetodoPago(self.metodo.get()))
        if recibo is None:
            # None = la compra no se completó. Siempre se repinta con datos frescos.
            self.refrescar()
            messagebox.showwarning("Compra no completada",
                                   "No se pudo completar la compra. Es posible que algún asiento "
                                   "ya no esté disponible; el mapa se actualizó.")
            return
        self.app.show(ReciboFrame, recibo=recibo)


# RECIBO
class ReciboFrame(ttk.Frame):
    def __init__(self, parent, app, recibo):
        super().__init__(parent, padding=40)
        ttk.Label(self, text="¡Compra exitosa!", font=("Helvetica", 20, "bold")).pack(pady=(20, 15))
        caja = ttk.LabelFrame(self, text="Recibo", padding=20)
        caja.pack()
        filas = [("Transacción", recibo["transaccion_id"]), ("Cliente", recibo["usuario"]),
                 ("Película", recibo["pelicula"]), ("Sala", recibo["sala"]),
                 ("Horario", fmt_fecha(recibo["horario"])),
                 ("Asientos", ", ".join(recibo["asientos"])),
                 ("Método de pago", recibo["metodo_pago"]), ("Total", f"${recibo['total']:,}")]
        for i, (k, v) in enumerate(filas):
            ttk.Label(caja, text=f"{k}:", font=("Helvetica", 10, "bold")).grid(row=i, column=0, sticky="e", padx=6, pady=2)
            ttk.Label(caja, text=v).grid(row=i, column=1, sticky="w", padx=6, pady=2)
        botones = ttk.Frame(self)
        botones.pack(pady=20)
        ttk.Button(botones, text="Volver a la cartelera",
                   command=lambda: app.show(CarteleraFrame)).pack(side="left", padx=6)
        ttk.Button(botones, text="Mi historial",
                   command=lambda: app.show(HistorialFrame)).pack(side="left", padx=6)


#HISTORIAL
class HistorialFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=15)
        ttk.Label(self, text="Mis compras", style="Titulo.TLabel").pack(anchor="w")
        columnas = [("fecha", "Fecha", 140), ("asientos", "Asientos", 160), ("total", "Total", 90),
                    ("metodo", "Método", 110), ("estado", "Estado", 90)]
        tabla = ttk.Treeview(self, columns=[c[0] for c in columnas], show="headings")
        for col, texto, ancho in columnas:
            tabla.heading(col, text=texto)
            tabla.column(col, width=ancho, anchor="center")
        tabla.pack(fill="both", expand=True, pady=10)
        compras = app.svc.historial_usuario(app.usuario["_id"])
        for t in compras:
            tabla.insert("", "end", values=(fmt_fecha(t["fecha"]), ", ".join(t["asientos"]),
                                            f"${t['total']:,}", t["metodo_pago"], t["estado"]))
        if not compras:
            ttk.Label(self, text="Aún no has comprado entradas.").pack()
        ttk.Button(self, text="Volver", command=lambda: app.show(CarteleraFrame)).pack(anchor="e")

# ---------------------------------------------------------------- ADMINISTRACIÓN
class AdminFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=15)
        self.app = app
        if not app.es_admin():   # por si alguien llama a show(AdminFrame) directamente
            self.after(0, app.cerrar_sesion)
            return

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="Panel de Administración", style="Titulo.TLabel").pack(side="left")
        ttk.Button(top, text="Volver", command=self._volver).pack(side="right")

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        tab_pelicula = ttk.Frame(notebook, padding=20)
        tab_auditorio = ttk.Frame(notebook, padding=20)
        tab_funcion = ttk.Frame(notebook, padding=20)

        notebook.add(tab_pelicula, text="1. Crear Película")
        notebook.add(tab_auditorio, text="2. Crear Auditorio")
        notebook.add(tab_funcion, text="3. Crear Función")

        self._build_pelicula_form(tab_pelicula)
        self._build_auditorio_form(tab_auditorio)
        self._build_funcion_form(tab_funcion)

        # Recargar combos cada vez que el usuario cambie a la pestaña de Funciones
        notebook.bind("<<NotebookTabChanged>>", lambda e: self._cargar_combos_funcion())

    def _volver(self):
        self.app.show(CarteleraFrame)

    # ---------------- FORMULARIO PELÍCULA ----------------
    def _build_pelicula_form(self, parent):
        ttk.Label(parent, text="Nombre:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.p_nombre = ttk.Entry(parent, width=40)
        self.p_nombre.grid(row=0, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Género:").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.p_genero = ttk.Entry(parent, width=40)
        self.p_genero.grid(row=1, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Duración (min):").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        self.p_duracion = ttk.Entry(parent, width=15)
        self.p_duracion.grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Descripción:").grid(row=3, column=0, sticky="ne", padx=6, pady=6)
        self.p_desc = tk.Text(parent, width=40, height=4)
        self.p_desc.grid(row=3, column=1, sticky="w", pady=6)

        self.p_activa = tk.BooleanVar(value=True)
        ttk.Checkbutton(parent, text="Película activa en cartelera",
                        variable=self.p_activa).grid(row=4, column=1, sticky="w", pady=6)

        ttk.Button(parent, text="Guardar Película",
                   command=self._guardar_pelicula).grid(row=5, column=1, sticky="w", pady=12)

    def _guardar_pelicula(self):
        nombre = self.p_nombre.get().strip()
        genero = self.p_genero.get().strip()
        duracion_txt = self.p_duracion.get().strip()
        descripcion = self.p_desc.get("1.0", "end").strip()

        if not (nombre and genero and duracion_txt and descripcion):
            messagebox.showwarning("Faltan datos", "Todos los campos de la película son obligatorios.")
            return
        try:
            duracion = int(duracion_txt)
            if duracion <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Dato inválido", "La duración debe ser un número entero positivo.")
            return

        ok = self.app.svc.movie_creation({
            "nombre": nombre,
            "genero": genero,
            "duracion": duracion,
            "descripcion": descripcion,
            "activa": self.p_activa.get(),
        })
        if ok:
            messagebox.showinfo("Éxito", f"Película '{nombre}' creada correctamente.")
            self.p_nombre.delete(0, "end")
            self.p_genero.delete(0, "end")
            self.p_duracion.delete(0, "end")
            self.p_desc.delete("1.0", "end")
            self.p_activa.set(True)
        else:
            messagebox.showerror("Error", "No se pudo crear la película (puede que ya exista ese nombre).")

    # ---------------- FORMULARIO AUDITORIO ----------------
    def _build_auditorio_form(self, parent):
        ttk.Label(parent, text="Nombre de la sala:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.a_nombre = ttk.Entry(parent, width=30)
        self.a_nombre.grid(row=0, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Filas (1 a 26):").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.a_filas = ttk.Spinbox(parent, from_=1, to=26, width=10)
        self.a_filas.set(5)
        self.a_filas.grid(row=1, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Columnas (mín. 1):").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        self.a_columnas = ttk.Spinbox(parent, from_=1, to=50, width=10)
        self.a_columnas.set(8)
        self.a_columnas.grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Nota: 26 filas máx. corresponde a letras A-Z.",
                  foreground="#555").grid(row=3, column=1, sticky="w", pady=4)

        ttk.Button(parent, text="Guardar Auditorio",
                   command=self._guardar_auditorio).grid(row=4, column=1, sticky="w", pady=12)

    def _guardar_auditorio(self):
        nombre = self.a_nombre.get().strip()
        if not nombre:
            messagebox.showwarning("Faltan datos", "El nombre del auditorio es obligatorio.")
            return
        try:
            filas = int(self.a_filas.get())
            columnas = int(self.a_columnas.get())
            if not (1 <= filas <= 26) or columnas < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Dato inválido", "Filas debe estar entre 1 y 26, y columnas >= 1.")
            return

        ok = self.app.svc.auditorium_creation({
            "nombre": nombre,
            "fila": filas,
            "columna": columnas,
        })
        if ok:
            messagebox.showinfo("Éxito", f"Auditorio '{nombre}' ({filas * columnas} asientos) creado.")
            self.a_nombre.delete(0, "end")
        else:
            messagebox.showerror("Error", "No se pudo crear el auditorio (puede que ya exista ese nombre).")

    # ---------------- FORMULARIO FUNCIÓN ----------------
    def _build_funcion_form(self, parent):
        self._map_peliculas = {}
        self._map_auditorios = {}

        ttk.Label(parent, text="Película:").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        self.f_pelicula = ttk.Combobox(parent, state="readonly", width=38)
        self.f_pelicula.grid(row=0, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Auditorio / Sala:").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        self.f_auditorio = ttk.Combobox(parent, state="readonly", width=38)
        self.f_auditorio.grid(row=1, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Fecha (DD/MM/AAAA):").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        self.f_fecha = ttk.Entry(parent, width=18)
        self.f_fecha.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.f_fecha.grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Hora (HH:MM):").grid(row=3, column=0, sticky="e", padx=6, pady=6)
        self.f_hora = ttk.Entry(parent, width=18)
        self.f_hora.insert(0, "19:30")
        self.f_hora.grid(row=3, column=1, sticky="w", pady=6)

        ttk.Label(parent, text="Precio ($):").grid(row=4, column=0, sticky="e", padx=6, pady=6)
        self.f_precio = ttk.Entry(parent, width=18)
        self.f_precio.grid(row=4, column=1, sticky="w", pady=6)

        ttk.Button(parent, text="Programar Función",
                   command=self._guardar_funcion).grid(row=5, column=1, sticky="w", pady=12)

        self._cargar_combos_funcion()

    def _cargar_combos_funcion(self):
        peliculas = self.app.svc.listar_todas_peliculas()
        auditorios = self.app.svc.listar_auditorios()

        self._map_peliculas = {f"{p['nombre']} ({p['duracion']} min)": p["_id"] for p in peliculas}
        self._map_auditorios = {
            f"{a['nombre']} ({a['fila']}x{a['columna']} = {a['fila']*a['columna']} asientos)": a["_id"]
            for a in auditorios
        }

        self.f_pelicula["values"] = list(self._map_peliculas.keys())
        self.f_auditorio["values"] = list(self._map_auditorios.keys())
        if self.f_pelicula["values"]:
            self.f_pelicula.current(0)
        if self.f_auditorio["values"]:
            self.f_auditorio.current(0)

    def _guardar_funcion(self):
        p_key = self.f_pelicula.get()
        a_key = self.f_auditorio.get()
        if not p_key or not a_key:
            messagebox.showwarning("Faltan datos", "Debes crear y seleccionar una película y un auditorio.")
            return

        try:
            horario = datetime.strptime(
                f"{self.f_fecha.get().strip()} {self.f_hora.get().strip()}",
                "%d/%m/%Y %H:%M"
            )
        except ValueError:
            messagebox.showwarning("Fecha inválida", "Usa el formato DD/MM/AAAA para fecha y HH:MM (24h) para hora.")
            return

        try:
            precio = int(self.f_precio.get().strip())
            if precio <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Precio inválido", "El precio debe ser un número entero mayor a 0.")
            return

        ok = self.app.svc.function_creation({
            "pelicula_id": self._map_peliculas[p_key],
            "auditorium_id": self._map_auditorios[a_key],
            "horario": horario,
            "precio": precio,
        })
        if ok:
            messagebox.showinfo("Éxito", "Función programada y asientos generados correctamente.")
            self.f_precio.delete(0, "end")
        else:
            messagebox.showerror("Error", "No se pudo crear la función (verifica que el auditorio no esté ocupado en ese horario).")