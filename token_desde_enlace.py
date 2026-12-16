"""Saca el token de Moodle cuando entras con Google/Microsoft (sin contraseña de Moodle).

Pasos:
 1. Entra en tu Moodle con Chrome o Edge, como siempre.
 2. En esa misma pestaña, abre la dirección que te muestra este script.
 3. Pulsa F12 -> pestaña "Console". Verás un error con un enlace que empieza por
    moodlemobile://token=...  Cópialo entero y pégalo aquí.
"""
import base64
import re

from moodle import Moodle, MoodleError

URL_POR_DEFECTO = "https://educaciodigital.cat/instorredemalla/moodle"

url = input(f"URL de tu Moodle [Enter = {URL_POR_DEFECTO}]: ").strip().rstrip("/") or URL_POR_DEFECTO

print("\n1) Entra en tu Moodle con el navegador (con tu cuenta del instituto).")
print("2) En esa misma pestaña, abre esta dirección:\n")
print(f"   {url}/admin/tool/mobile/launch.php?service=moodle_mobile_app&passport=12345&urlscheme=moodlemobile\n")
print("3) La página se quedará en blanco o dará un aviso. Pulsa F12, ve a la pestaña 'Console'")
print("   y copia el enlace que empieza por  moodlemobile://token=  (entero).\n")

enlace = input("Pega aquí el enlace: ").strip().strip("'\"")
m = re.search(r"token=([A-Za-z0-9+/=_-]+)", enlace)
if not m:
    raise SystemExit("No encuentro 'token=' en lo que has pegado. Copia el enlace completo.")

codigo = m.group(1)
codigo += "=" * (-len(codigo) % 4)
try:
    partes = base64.b64decode(codigo.replace("-", "+").replace("_", "/")).decode().split(":::")
    token = partes[1]
except Exception:
    raise SystemExit("El enlace no tiene el formato esperado. Copia el enlace completo otra vez.")

try:
    info = Moodle(url, token).info()
except MoodleError as e:
    raise SystemExit(f"Moodle ha rechazado el token: {e}")
except Exception as e:
    raise SystemExit(f"No he podido comprobar el token: {e}")

print(f"\n¡Funciona! Conectado como {info.get('fullname')}.")
print(f"\nMOODLE_URL   = {url}")
print(f"MOODLE_TOKEN = {token}")
print("\nGuarda estos dos valores como secretos en GitHub. No compartas el token con nadie.")
