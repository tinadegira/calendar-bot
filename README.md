# 📅 WhatsApp → Google Calendar Bot

Bot de Telegram que convierte mensajes de WhatsApp en eventos de Google Calendar automáticamente.

## Cómo usar

1. Copia un mensaje de WhatsApp con info de un evento
2. Pégalo en el chat del bot
3. El bot detecta el evento y te da un enlace para agregarlo a Google Calendar con 1 clic

## Variables de entorno necesarias

| Variable | Descripción |
|----------|-------------|
| `TELEGRAM_TOKEN` | Token de tu bot (obtenido de @BotFather) |
| `GEMINI_API_KEY` | API Key de Google Gemini (aistudio.google.com) |

## Deploy en Render.com

1. Sube este código a un repositorio de GitHub
2. Ve a render.com → New → Background Worker
3. Conecta el repositorio
4. Agrega las variables de entorno
5. Deploy!
