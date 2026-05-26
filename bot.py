import os
import re
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import google.generativeai as genai
from urllib.parse import urlencode
from datetime import datetime
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

PROMPT = """Analiza el siguiente mensaje y extrae TODOS los eventos o citas que encuentres.

Para cada evento devuelve un JSON con este formato exacto:
{
  "eventos": [
    {
      "titulo": "nombre del evento",
      "fecha": "YYYYMMDD",
      "hora_inicio": "HHmm",
      "hora_fin": "HHmm",
      "descripcion": "detalles adicionales si los hay",
      "lugar": "lugar si se menciona"
    }
  ]
}

Reglas:
- Si no hay hora, usa 09:00 como hora de inicio y 10:00 como fin
- Si no hay fecha clara, intenta inferirla del contexto (hoy es {fecha_hoy})
- Si no hay evento claro, devuelve: {{"eventos": []}}
- Responde SOLO con el JSON, sin texto adicional ni backticks

Mensaje:
{mensaje}
"""

def crear_link_calendar(evento):
    titulo = evento.get("titulo", "Evento")
    fecha = evento.get("fecha", "")
    hora_inicio = evento.get("hora_inicio", "0900")
    hora_fin = evento.get("hora_fin", "1000")
    descripcion = evento.get("descripcion", "")
    lugar = evento.get("lugar", "")

    if not fecha:
        return None

    start = f"{fecha}T{hora_inicio}00"
    end = f"{fecha}T{hora_fin}00"

    params = {
        "action": "TEMPLATE",
        "text": titulo,
        "dates": f"{start}/{end}",
        "details": descripcion,
        "location": lugar,
    }

    return "https://calendar.google.com/calendar/render?" + urlencode(params)


async def procesar_mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = update.message.text or update.message.caption or ""

    if not texto.strip():
        await update.message.reply_text("✉️ Envíame un mensaje de WhatsApp con info de un evento.")
        return

    await update.message.reply_text("🔍 Analizando el mensaje...")

    fecha_hoy = datetime.now().strftime("%Y-%m-%d (%A)")
    prompt_final = PROMPT.format(mensaje=texto, fecha_hoy=fecha_hoy)

    try:
        response = model.generate_content(prompt_final)
        raw = response.text.strip()

        # Limpiar backticks si Gemini los agrega
        raw = re.sub(r"```json|```", "", raw).strip()

        data = json.loads(raw)
        eventos = data.get("eventos", [])

        if not eventos:
            await update.message.reply_text(
                "🤷 No encontré ningún evento en ese mensaje.\n\n"
                "Intenta con algo como:\n"
                "_'Reunión el martes 3 de junio a las 3pm en la oficina'_",
                parse_mode="Markdown"
            )
            return

        respuesta = "📅 *Eventos encontrados:*\n\n"
        for i, evento in enumerate(eventos, 1):
            link = crear_link_calendar(evento)
            titulo = evento.get("titulo", "Sin título")
            fecha = evento.get("fecha", "")
            hora = evento.get("hora_inicio", "")
            lugar = evento.get("lugar", "")

            # Formatear fecha legible
            try:
                fecha_legible = datetime.strptime(fecha, "%Y%m%d").strftime("%d/%m/%Y")
            except:
                fecha_legible = fecha

            respuesta += f"*{i}. {titulo}*\n"
            respuesta += f"📆 {fecha_legible}"
            if hora:
                respuesta += f" a las {hora[:2]}:{hora[2:]}"
            if lugar:
                respuesta += f"\n📍 {lugar}"
            respuesta += "\n"

            if link:
                respuesta += f"[➕ Agregar a Google Calendar]({link})\n"

            respuesta += "\n"

        await update.message.reply_text(respuesta, parse_mode="Markdown", disable_web_page_preview=True)

    except json.JSONDecodeError:
        logger.error(f"JSON inválido de Gemini: {raw}")
        await update.message.reply_text("⚠️ No pude procesar la respuesta. Intenta de nuevo.")
    except Exception as e:
        logger.error(f"Error: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT | filters.CAPTION, procesar_mensaje))
    logger.info("Bot iniciado...")
    app.run_polling()


if __name__ == "__main__":
    main()
