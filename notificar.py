"""Envío de notificaciones al móvil con ntfy (https://ntfy.sh)."""
import base64
import os
import requests

SERVIDOR = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")


def _tema():
    return os.environ["NTFY_TOPIC"]


def enviar(titulo, mensaje, prioridad=3, etiquetas=None, enlace=None, acciones=None):
    datos = {
        "topic": _tema(),
        "title": titulo,
        "message": mensaje,
        "priority": prioridad,
        "tags": etiquetas or [],
    }
    if enlace:
        datos["click"] = enlace
    if acciones:
        datos["actions"] = acciones
    r = requests.post(SERVIDOR, json=datos, timeout=30)
    r.raise_for_status()


def _cabecera_utf8(texto):
    # ntfy acepta cabeceras codificadas (RFC 2047) para poder usar tildes y ñ
    return "=?UTF-8?B?" + base64.b64encode(texto.encode("utf-8")).decode() + "?="


def enviar_archivo(ruta, titulo, mensaje):
    """Manda un archivo como adjunto: te llega a la notificación y lo abres desde el móvil.
    (En ntfy.sh los adjuntos caducan a las pocas horas: descárgalo cuando te llegue.)"""
    nombre = os.path.basename(ruta)
    nombre_ascii = nombre.encode("ascii", "ignore").decode() or "documento.docx"
    with open(ruta, "rb") as f:
        r = requests.put(
            f"{SERVIDOR}/{_tema()}",
            data=f,
            headers={
                "Filename": nombre_ascii,
                "Title": _cabecera_utf8(titulo),
                "Message": _cabecera_utf8(mensaje),
                "Tags": "page_facing_up",
            },
            timeout=120,
        )
    r.raise_for_status()
