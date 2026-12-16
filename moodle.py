"""Cliente mínimo para la API de servicios web de Moodle (la misma que usa la app oficial)."""
import os
import requests

# Algunos Moodle (como el de educaciodigital.cat) rechazan con 403 a los programas
# que se presentan como "python-requests". Nos identificamos como un cliente móvil de Moodle.
CABECERAS = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) MoodleMobile"}


class MoodleError(Exception):
    pass


class Moodle:
    def __init__(self, url=None, token=None):
        self.url = (url or os.environ["MOODLE_URL"]).rstrip("/")
        self.token = token or os.environ["MOODLE_TOKEN"]

    def call(self, funcion, **params):
        datos = {"wstoken": self.token, "wsfunction": funcion, "moodlewsrestformat": "json"}
        datos.update(_aplanar(params))
        r = requests.post(f"{self.url}/webservice/rest/server.php", data=datos, headers=CABECERAS, timeout=60)
        r.raise_for_status()
        res = r.json()
        if isinstance(res, dict) and "exception" in res:
            raise MoodleError(f"{funcion}: {res.get('message')} ({res.get('errorcode')})")
        return res

    # --- funciones útiles ---------------------------------------------------
    def info(self):
        return self.call("core_webservice_get_site_info")

    def eventos_pendientes(self, desde, hasta, limite=50):
        """Actividades con fecha de entrega que aún NO has completado/entregado
        (tareas, cuestionarios, foros evaluables...)."""
        res = self.call(
            "core_calendar_get_action_events_by_timesort",
            timesortfrom=desde, timesortto=hasta, limitnum=limite,
        )
        return res.get("events", [])

    def tareas(self):
        """Todas las tareas (assign) de tus cursos, con enunciado incluido."""
        res = self.call("mod_assign_get_assignments")
        lista = []
        for curso in res.get("courses", []):
            for a in curso.get("assignments", []):
                a["curso"] = curso.get("fullname", "")
                lista.append(a)
        return lista


def _aplanar(d, prefijo=""):
    """Convierte listas/dicts al formato que espera Moodle: clave[0]=..., clave[x]=..."""
    plano = {}
    for k, v in d.items():
        clave = f"{prefijo}[{k}]" if prefijo else k
        if isinstance(v, dict):
            plano.update(_aplanar(v, clave))
        elif isinstance(v, (list, tuple)):
            plano.update(_aplanar(dict(enumerate(v)), clave))
        else:
            plano[clave] = v
    return plano


def obtener_token(url, usuario, contrasena):
    r = requests.post(
        f"{url.rstrip('/')}/login/token.php",
        data={"username": usuario, "password": contrasena, "service": "moodle_mobile_app"},
        headers=CABECERAS,
        timeout=60,
    )
    r.raise_for_status()
    res = r.json()
    if "token" not in res:
        raise MoodleError(res.get("error", str(res)))
    return res["token"]
