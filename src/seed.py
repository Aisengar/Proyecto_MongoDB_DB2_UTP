"""Datos de demostración (idempotente: correrlo dos veces no duplica nada).
    python seed.py            -> cine_db
    python seed.py --prueba   -> cine_prueba_db
"""
import sys
from datetime import datetime, timedelta
from services.cine_service import CineService


def sembrar(svc: CineService):
    svc.user_creation({"documento": "1000", "nombre": "Usuario Demo",
                       "correo_electronico": "demo@correo.com",
                       "preferencias_peliculas": ["Drama", "Ciencia ficción"],
                       "fecha_registro": datetime.now()})

    peliculas = [
        {"nombre": "Horizonte Rojo", "genero": "Ciencia ficción", "duracion": 128,
         "descripcion": "Una tripulación descubre una señal en los anillos de Marte.", "activa": True},
        {"nombre": "La Última Función", "genero": "Drama", "duracion": 105,
         "descripcion": "El dueño de un cine antiguo lucha por no cerrar.", "activa": True},
        {"nombre": "Risas en Bogotá", "genero": "Comedia", "duracion": 95,
         "descripcion": "Tres amigos y un taxi con el tanque vacío.", "activa": True},
        {"nombre": "Clásico Retirado", "genero": "Aventura", "duracion": 110,
         "descripcion": "Ya no está en cartelera.", "activa": False},
    ]
    for p in peliculas:
        svc.movie_creation(p)

    svc.auditorium_creation({"nombre": "Sala 1", "fila": 5, "columna": 8})
    svc.auditorium_creation({"nombre": "Sala 2", "fila": 4, "columna": 6})

    salas = {n: str(svc.auditorium.findOne({"nombre": n})["_id"]) for n in ("Sala 1", "Sala 2")}
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # (película, hora, sala, precio): nunca dos funciones a la misma hora en la misma sala
    programacion = [
        ("Horizonte Rojo", 16, "Sala 1", 14000), ("Horizonte Rojo", 19, "Sala 2", 18000),
        ("La Última Función", 19, "Sala 1", 16000), ("La Última Función", 16, "Sala 2", 12000),
        ("Risas en Bogotá", 21, "Sala 1", 13000), ("Risas en Bogotá", 21, "Sala 2", 12000),
    ]
    for nombre, hora, sala, precio in programacion:
        pid = str(svc.movie.findOne({"nombre": nombre})["_id"])
        for dia in (1, 2):
            svc.function_creation({"pelicula_id": pid, "auditorium_id": salas[sala],
                                   "horario": hoy + timedelta(days=dia, hours=hora),
                                   "precio": precio})
    print("Seed listo. Usuario demo: documento 1000")


if __name__ == "__main__":
    sembrar(CineService("cine_prueba_db" if "--prueba" in sys.argv else "cine_db"))