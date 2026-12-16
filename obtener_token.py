"""Obtiene tu token de Moodle (se ejecuta UNA vez, en tu ordenador).

La contraseña solo se envía a tu Moodle y no se guarda en ningún sitio.
El token que te devuelve es lo que pondrás como secreto MOODLE_TOKEN en GitHub.
"""
from getpass import getpass

from moodle import Moodle, MoodleError, obtener_token

url = input("URL de tu Moodle (ej. https://moodle.tuinstituto.es): ").strip().rstrip("/")
usuario = input("Usuario: ").strip()
contrasena = getpass("Contraseña (no se ve al escribir): ")

try:
    token = obtener_token(url, usuario, contrasena)
except MoodleError as e:
    print(f"\nMoodle no ha dado el token: {e}")
    print("Si tu instituto entra con Google/Microsoft o tiene la app móvil desactivada, mira la guía (LEEME.md).")
    raise SystemExit(1)

info = Moodle(url, token).info()
print(f"\n¡Funciona! Conectado como {info.get('fullname')}.")
print(f"\nMOODLE_URL   = {url}")
print(f"MOODLE_TOKEN = {token}")
print("\nGuarda estos dos valores como secretos en GitHub. No compartas el token con nadie.")
