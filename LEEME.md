# Avisos de Moodle en el móvil (+ borradores en Word)

Este programa revisa tu Moodle **cada hora, en la nube** (con GitHub Actions, gratis),
así que tu ordenador puede estar apagado. Te avisa en el móvil con **ntfy**:

| Cuándo | Aviso |
|---|---|
| Aparece una tarea nueva | 🆕 Nueva tarea |
| Cada mañana a las 8:00 | 📚 Resumen de las entregas de los próximos 7 días |
| Faltan 3 días | ⏰ aviso normal |
| Falta 1 día | ⏰ aviso importante |
| Faltan 6 horas y 1 hora | 🚨 aviso urgente |

Solo avisa de lo que **aún no has entregado**: cuando entregas una tarea, deja de avisarte.
Al tocar el aviso se abre la tarea en Moodle, y el botón **"Hacer documento"** te genera
un borrador en Word (.docx) que te llega al móvil.

---

## Paso 1 · ntfy en el móvil (2 minutos)

1. Instala **ntfy** desde Google Play o la App Store.
2. Pulsa **+** y suscríbete a un tema con un nombre **largo e inventado**, por ejemplo
   `moodle-pablo-x7k29qf3m`. Quien adivine el nombre podría leer tus avisos, así que
   no uses algo fácil como `moodle`.
3. Apúntate ese nombre: es tu **NTFY_TOPIC**.

## Paso 2 · Sacar tu token de Moodle (una sola vez, en tu ordenador)

Python ya está instalado. Abre PowerShell en esta carpeta y ejecuta:

```
python obtener_token.py
```

Escribe la URL de tu Moodle, tu usuario y tu contraseña. Te mostrará tu **MOODLE_URL** y tu **MOODLE_TOKEN**.

**¿Entras a Moodle con tu cuenta de Google o Microsoft del instituto?** Entonces el script no
funcionará. Prueba esto: en Moodle, ve a tu perfil → **Preferencias** → **Claves de seguridad**.
Si aparece "Moodle mobile web service", esa clave es tu token. Si no aparece ninguna, tu
instituto tiene desactivado el acceso para apps y no se puede usar la API (pregunta en el instituto).

## Paso 3 · Subirlo a GitHub (para que se ejecute solo)

1. Crea una cuenta en https://github.com.
2. Crea un repositorio nuevo, **Private** (privado), por ejemplo `moodle-avisos`.
3. Sube todos los archivos de esta carpeta, **incluida la carpeta `.github`**.
   Lo más fácil es arrastrarlos en "uploading an existing file" desde Chrome o Edge.
4. En el repositorio, ve a **Settings → Secrets and variables → Actions → New repository secret**
   y crea estos secretos:

   | Nombre | Valor |
   |---|---|
   | `MOODLE_URL` | la URL de tu Moodle, ej. `https://moodle.tuinstituto.es` |
   | `MOODLE_TOKEN` | el token del paso 2 |
   | `NTFY_TOPIC` | el nombre del tema del paso 1 |
   | `ANTHROPIC_API_KEY` | solo para los documentos (paso 5) |

5. Ve a la pestaña **Actions**, activa los workflows si te lo pide, entra en **Avisos de Moodle**
   y pulsa **Run workflow**. En unos segundos te llegará al móvil el resumen de tus entregas.

A partir de ahí se ejecuta solo cada hora.

> Si el paso "Guardar estado" falla con un error de permisos: **Settings → Actions → General →
> Workflow permissions → Read and write permissions**.

## Paso 4 · Generar un documento

Cuando te llegue un aviso de una tarea, pulsa **"Hacer documento (id 1234)"**. Se abrirá GitHub:

1. Pulsa **Run workflow** (si no ves el botón en el móvil, activa "Versión de escritorio" en el navegador).
2. Escribe el **id** que salía en el aviso y, si quieres, unas indicaciones ("máximo 2 páginas"...).
3. Al cabo de 1 o 2 minutos te llega al móvil una notificación con el **.docx adjunto**.
   También lo puedes descargar en GitHub (Actions → la ejecución → *Artifacts*) durante 7 días.

El programa también lee los **PDF, imágenes y archivos de Word/texto** que el profesor haya adjuntado al enunciado.

## Paso 5 · Clave de la API de Claude (solo para los documentos)

1. Crea una cuenta en https://console.anthropic.com (es distinta de la de claude.ai).
2. En **Billing**, añade saldo (el mínimo son unos 5 $).
3. En **API Keys**, crea una clave y guárdala como secreto `ANTHROPIC_API_KEY` en GitHub.

Cada documento cuesta aproximadamente **entre 10 y 30 céntimos**. Los avisos no cuestan nada.

Úsalo como **borrador y guía**: el documento lleva un aviso en rojo y deja marcadores como
`[CAPTURA: ...]` donde tienes que hacer tú la práctica.

---

## Cosas a saber

- **Coste de GitHub:** los repositorios privados tienen 2000 minutos gratis al mes; esto usa unos 720.
- **GitHub retrasa a veces** las ejecuciones programadas unos minutos. No se salta avisos.
- **Cambiar los avisos:** al principio de `avisos.py` puedes cambiar `UMBRALES` y `HORA_RESUMEN`.
- **Si cambias tu contraseña de Moodle**, quizá tengas que sacar otro token y actualizar el secreto.
