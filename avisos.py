"""Revisa Moodle y te avisa al móvil (ntfy) de las entregas que se acercan.

Se ejecuta cada hora en GitHub Actions. Guarda en estado.json qué avisos ya ha
mandado para no repetirlos.

Uso local:
    python avisos.py            # ejecución normal
    python avisos.py --prueba   # lista tus tareas y manda una notificación de prueba
"""
import json
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from moodle import Moodle
import notificar

ZONA = ZoneInfo("Europe/Madrid")
ESTADO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estado.json")

# Avisos que recibirás antes de cada entrega (en horas) y su prioridad en ntfy (1-5)
UMBRALES = [(72, 3), (24, 4), (6, 5), (1, 5)]
DIAS_A_MIRAR = 21          # cuántos días hacia delante busca entregas
HORA_RESUMEN = 8           # hora del resumen diario (hora de España)

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fecha_bonita(ts):
    d = datetime.fromtimestamp(ts, ZONA)
    return f"{DIAS[d.weekday()]} {d.day}/{d.month} a las {d:%H:%M}"


def falta(segundos):
    h = int(segundos // 3600)
    if h >= 48:
        return f"{h // 24} días"
    if h >= 1:
        return f"{h} h"
    return f"{max(int(segundos // 60), 0)} min"


def cargar_estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"avisos": {}, "ultimo_resumen": None, "inicializado": False}


def guardar_estado(estado):
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2, sort_keys=True)


def boton_documento(ev):
    """Botón 'Hacer documento' que abre el workflow de GitHub para generar el borrador."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo or ev.get("modulename") != "assign":
        return None
    return [{
        "action": "view",
        "label": f"Hacer documento (id {ev['instance']})",
        "url": f"https://github.com/{repo}/actions/workflows/documento.yml",
    }]


def linea(ev, ahora):
    curso = (ev.get("course") or {}).get("shortname") or (ev.get("course") or {}).get("fullname", "")
    return f"• {ev['name']} [{curso}] — {fecha_bonita(ev['timesort'])} (faltan {falta(ev['timesort'] - ahora)})"


def main():
    prueba = "--prueba" in sys.argv
    moodle = Moodle()
    ahora = int(time.time())
    eventos = moodle.eventos_pendientes(ahora, ahora + DIAS_A_MIRAR * 86400)
    eventos = [e for e in eventos if e.get("timesort", 0) > ahora]
    eventos.sort(key=lambda e: e["timesort"])

    if prueba:
        info = moodle.info()
        print(f"Conectado a Moodle como: {info.get('fullname')}")
        print(f"Entregas pendientes en los próximos {DIAS_A_MIRAR} días: {len(eventos)}")
        for ev in eventos:
            print(" ", linea(ev, ahora), f"| tipo={ev.get('modulename')} id={ev.get('instance')}")
        notificar.enviar("✅ Avisos de Moodle funcionando",
                         f"Conectado como {info.get('fullname')}. Tienes {len(eventos)} entregas pendientes.",
                         etiquetas=["white_check_mark"])
        print("Notificación de prueba enviada. Mira el móvil.")
        return

    estado = cargar_estado()
    avisos = estado.setdefault("avisos", {})
    primera_vez = not estado.get("inicializado")

    for ev in eventos:
        clave = str(ev["id"])
        restante = ev["timesort"] - ahora
        enviados = avisos.get(clave)

        if enviados is None:
            enviados = avisos[clave] = []
            if not primera_vez:
                notificar.enviar(
                    f"🆕 Nueva tarea: {ev['name']}",
                    linea(ev, ahora),
                    prioridad=3, etiquetas=["new"], enlace=ev.get("url"),
                    acciones=boton_documento(ev),
                )

        # El aviso más urgente que toque y que aún no se haya mandado
        pendientes = [(h, p) for h, p in UMBRALES if restante <= h * 3600 and h not in enviados]
        if pendientes:
            h, p = min(pendientes)
            emoji = "🚨" if h <= 6 else "⏰"
            notificar.enviar(
                f"{emoji} Quedan {falta(restante)}: {ev['name']}",
                linea(ev, ahora) + "\nToca para abrirla en Moodle.",
                prioridad=p, etiquetas=["warning"], enlace=ev.get("url"),
                acciones=boton_documento(ev),
            )
            # marca también los umbrales más largos para no mandar avisos atrasados
            for hh, _ in UMBRALES:
                if hh >= h and hh not in enviados:
                    enviados.append(hh)

    # Resumen diario por la mañana (y uno inicial la primera vez)
    hoy = datetime.now(ZONA)
    if primera_vez or (hoy.hour >= HORA_RESUMEN and estado.get("ultimo_resumen") != hoy.date().isoformat()):
        proximos = [e for e in eventos if e["timesort"] - ahora <= 7 * 86400]
        if proximos:
            cuerpo = "\n".join(linea(e, ahora) for e in proximos)
            titulo = f"📚 {len(proximos)} entrega(s) en los próximos 7 días"
        else:
            cuerpo, titulo = "No tienes entregas en los próximos 7 días. 🎉", "📚 Resumen de Moodle"
        notificar.enviar(titulo, cuerpo, prioridad=2, etiquetas=["books"])
        estado["ultimo_resumen"] = hoy.date().isoformat()

    # Limpia del estado las tareas que ya no están pendientes (entregadas o vencidas)
    vivos = {str(e["id"]) for e in eventos}
    for clave in list(avisos):
        if clave not in vivos:
            del avisos[clave]

    estado["inicializado"] = True
    guardar_estado(estado)
    print(f"OK: {len(eventos)} entregas pendientes revisadas.")


if __name__ == "__main__":
    main()
