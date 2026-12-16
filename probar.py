"""Prueba en tu ordenador: lista tus entregas pendientes y manda un aviso de prueba al móvil."""
import os
import sys

URL_POR_DEFECTO = "https://educaciodigital.cat/instorredemalla/moodle"

os.environ["MOODLE_URL"] = input(f"URL de tu Moodle [Enter = {URL_POR_DEFECTO}]: ").strip() or URL_POR_DEFECTO
os.environ["MOODLE_TOKEN"] = input("MOODLE_TOKEN (pégalo con clic derecho): ").strip()
os.environ["NTFY_TOPIC"] = input("Nombre de tu tema de ntfy: ").strip()

sys.argv.append("--prueba")
import avisos  # noqa: E402

avisos.main()
