"""Genera un BORRADOR en Word (.docx) de una tarea de Moodle usando Claude.

Lee el enunciado de la tarea (y los PDF/imágenes/Word que haya adjuntado el
profesor), pide a Claude un borrador y lo guarda como documento editable.
Si NTFY_TOPIC está configurado, además te lo manda al móvil.

Uso:
    python generar_documento.py --listar
    python generar_documento.py --id 1234
    python generar_documento.py --buscar "práctica redes" --instrucciones "máximo 2 páginas"
"""
import argparse
import base64
import html
import io
import os
import re
import sys

import anthropic
import requests
from docx import Document
from docx.shared import Pt, RGBColor

from moodle import CABECERAS, Moodle
import notificar

MODELO = "claude-opus-5-5"
MAX_ADJUNTO = 20 * 1024 * 1024  # 20 MB

SISTEMA = """Eres un compañero que ayuda a un estudiante de un Ciclo Formativo de Grado Medio
de Sistemas Microinformáticos y Redes (España) a preparar sus entregas.
Escribe en español de España, con un nivel y un tono propios de un estudiante de grado medio:
claro, correcto y sin palabrería. Responde SOLO con el contenido del documento, en Markdown sencillo:
- títulos con #, ## y ###
- listas con "- " o "1. "
- negrita con **texto**
- comandos o código en bloques ``` ```
No uses tablas en Markdown: si hace falta una tabla, escríbela como lista.
Si la tarea pide capturas de pantalla, pruebas en una máquina o datos personales del alumno,
deja un marcador visible como [CAPTURA: qué debe mostrar] o [COMPLETAR: qué falta]
en lugar de inventártelo."""


def limpiar_html(texto):
    texto = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", texto or "", flags=re.I)
    texto = re.sub(r"<li[^>]*>", "- ", texto, flags=re.I)
    texto = re.sub(r"<[^>]+>", "", texto)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(texto)).strip()


def descargar(url, token):
    sep = "&" if "?" in url else "?"
    r = requests.get(f"{url}{sep}token={token}", headers=CABECERAS, timeout=120)
    r.raise_for_status()
    return r.content


def adjuntos_como_contenido(tarea, token):
    """Convierte los archivos adjuntos del enunciado en bloques que Claude puede leer."""
    bloques, ignorados = [], []
    for f in tarea.get("introattachments", []):
        nombre, url = f.get("filename", ""), f.get("fileurl", "")
        tipo = (f.get("mimetype") or "").lower()
        ext = nombre.lower().rsplit(".", 1)[-1] if "." in nombre else ""
        if f.get("filesize", 0) > MAX_ADJUNTO:
            ignorados.append(f"{nombre} (demasiado grande)")
            continue
        try:
            if ext == "pdf":
                datos = base64.b64encode(descargar(url, token)).decode()
                bloques.append({"type": "document", "title": nombre,
                                "source": {"type": "base64", "media_type": "application/pdf", "data": datos}})
            elif ext in ("png", "jpg", "jpeg", "gif", "webp"):
                media = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
                datos = base64.b64encode(descargar(url, token)).decode()
                bloques.append({"type": "image", "source": {"type": "base64", "media_type": media, "data": datos}})
            elif ext == "docx":
                doc = Document(io.BytesIO(descargar(url, token)))
                texto = "\n".join(p.text for p in doc.paragraphs)
                bloques.append({"type": "text", "text": f"--- Archivo adjunto: {nombre} ---\n{texto}"})
            elif ext in ("txt", "md", "csv") or tipo.startswith("text/"):
                texto = descargar(url, token).decode("utf-8", "replace")
                bloques.append({"type": "text", "text": f"--- Archivo adjunto: {nombre} ---\n{texto}"})
            else:
                ignorados.append(nombre)
        except requests.RequestException as e:
            ignorados.append(f"{nombre} (no se pudo descargar: {e})")
    return bloques, ignorados


def pedir_borrador(tarea, adjuntos, instrucciones):
    enunciado = limpiar_html(tarea.get("intro", ""))
    texto = (f"Asignatura: {tarea['curso']}\nTarea: {tarea['name']}\n\n"
             f"Enunciado:\n{enunciado or '(sin enunciado en Moodle)'}\n")
    if adjuntos:
        texto += "\nEl profesor ha adjuntado los archivos que tienes arriba.\n"
    if instrucciones:
        texto += f"\nIndicaciones del alumno: {instrucciones}\n"
    texto += "\nEscribe el documento de entrega."

    client = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY
    with client.beta.messages.stream(
        model=MODELO,
        max_tokens=64000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        system=SISTEMA,
        messages=[{"role": "user", "content": adjuntos + [{"type": "text", "text": texto}]}],
    ) as stream:
        respuesta = stream.get_final_message()

    if respuesta.stop_reason == "refusal":
        sys.exit("Claude no ha querido generar este documento.")
    return "".join(b.text for b in respuesta.content if b.type == "text")


# --- Markdown sencillo -> Word ------------------------------------------------
def _texto_con_negritas(parrafo, texto):
    for i, trozo in enumerate(re.split(r"\*\*(.+?)\*\*", texto)):
        if trozo:
            run = parrafo.add_run(trozo.replace("`", ""))
            run.bold = i % 2 == 1


def markdown_a_docx(md, tarea, ruta):
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    aviso = doc.add_paragraph()
    r = aviso.add_run("BORRADOR generado con IA: revísalo, complétalo y ponlo con tus palabras antes de entregarlo.")
    r.italic, r.font.color.rgb = True, RGBColor(0xC0, 0x00, 0x00)

    en_codigo = False
    for linea in md.splitlines():
        if linea.strip().startswith("```"):
            en_codigo = not en_codigo
            continue
        if en_codigo:
            p = doc.add_paragraph()
            run = p.add_run(linea)
            run.font.name, run.font.size = "Consolas", Pt(10)
            continue
        s = linea.strip()
        if not s:
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            doc.add_heading(m.group(2).replace("**", ""), level=min(len(m.group(1)) - 1, 3) if len(m.group(1)) > 1 else 0)
        elif re.match(r"^[-*]\s+", s):
            _texto_con_negritas(doc.add_paragraph(style="List Bullet"), re.sub(r"^[-*]\s+", "", s))
        elif re.match(r"^\d+[.)]\s+", s):
            _texto_con_negritas(doc.add_paragraph(style="List Number"), re.sub(r"^\d+[.)]\s+", "", s))
        else:
            _texto_con_negritas(doc.add_paragraph(), s)

    doc.core_properties.title = tarea["name"]
    doc.save(ruta)


def nombre_archivo(texto):
    limpio = re.sub(r"[^\w\s-]", "", texto, flags=re.UNICODE).strip()
    return re.sub(r"\s+", "_", limpio)[:60] or "tarea"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", type=int, help="id de la tarea (el que sale en el aviso)")
    ap.add_argument("--buscar", help="parte del nombre de la tarea")
    ap.add_argument("--instrucciones", default="", help="indicaciones extra para el borrador")
    ap.add_argument("--listar", action="store_true", help="muestra tus tareas y sus id")
    args = ap.parse_args()

    moodle = Moodle()
    tareas = moodle.tareas()

    if args.listar or not (args.id or args.buscar):
        for t in sorted(tareas, key=lambda t: t.get("duedate") or 0):
            print(f"id={t['id']:<6} {t['curso'][:30]:<30} {t['name']}")
        return

    if args.id:
        candidatas = [t for t in tareas if t["id"] == args.id]
    else:
        busca = args.buscar.lower()
        candidatas = [t for t in tareas if busca in t["name"].lower()]
    if not candidatas:
        sys.exit("No encuentro esa tarea. Usa --listar para ver los id.")
    if len(candidatas) > 1:
        print("Hay varias tareas que coinciden, usa --id:")
        for t in candidatas:
            print(f"  id={t['id']}  {t['curso']} — {t['name']}")
        sys.exit(1)

    tarea = candidatas[0]
    print(f"Tarea: {tarea['name']} ({tarea['curso']})")
    adjuntos, ignorados = adjuntos_como_contenido(tarea, moodle.token)
    if ignorados:
        print("Adjuntos que no se han podido leer:", ", ".join(ignorados))

    print("Pidiendo el borrador a Claude...")
    md = pedir_borrador(tarea, adjuntos, args.instrucciones)

    os.makedirs("salida", exist_ok=True)
    ruta = os.path.join("salida", f"{nombre_archivo(tarea['name'])}.docx")
    markdown_a_docx(md, tarea, ruta)
    print(f"Documento guardado en {ruta}")

    if os.environ.get("NTFY_TOPIC"):
        notificar.enviar_archivo(ruta, f"📄 Borrador listo: {tarea['name']}",
                                 "Ábrelo con Word o Google Docs y revísalo antes de entregar.")
        print("Enviado al móvil por ntfy.")


if __name__ == "__main__":
    main()
