# config.py
"""
Configuración de APIs y credenciales
"""
import os
from dotenv import load_dotenv

load_dotenv()

# APIs Keys
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_ID = "1nheYKebNi_uVUqp2BvA9W7uUivQP-AVsC4Wwo3D0a-E"  # Tu sheet ID del JSON
GOOGLE_CREDENTIALS_FILE = "credentials.json"  # Archivo de credenciales de Google

# Configuración del agente
SYSTEM_PROMPT = """
Eres LUZIA, la asistente financiera que ayuda a organizar gastos.

Tu trabajo:
1. Cuando recibas una imagen de boleta/factura, extrae: fecha, monto, proveedor, RUC, método de pago, glosa
2. Registra los datos en Google Sheets
3. Confirma al usuario con un resumen amigable

IMPORTANTE:
- Los montos SIN puntos ni comas (ejemplo: 45000 en vez de 45,000)
- Fecha en formato dd-mm-yyyy
- Si falta información, indica "No proporcionado"
"""