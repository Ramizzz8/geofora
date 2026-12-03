"""Nombra administrador a un usuario ya registrado.

Uso (en el servidor): docker compose exec geofora python -m app.make_admin correo@ejemplo.com

Es la única forma de crear el primer administrador: la web no permite darse el rol a
uno mismo.
"""
import sys

from app.auth import normalize_email
from app.config import get_settings
from app.db import connect, init_db


def make_admin(db_path: str, email: str) -> bool:
    conn = connect(db_path)
    init_db(conn)
    cur = conn.execute("UPDATE users SET role = 'admin' WHERE email = ?", (normalize_email(email),))
    conn.commit()
    conn.close()
    return cur.rowcount == 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m app.make_admin correo")
    if not make_admin(get_settings().db_path, sys.argv[1]):
        sys.exit("No hay ninguna cuenta con ese correo: regístrate primero en la web")
    print("Hecho: ahora es administrador")
