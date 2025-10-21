# tools.py
"""
Tools que el agente ReAct puede usar
"""
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage
import base64
import json
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from config import OPENAI_API_KEY, GOOGLE_SHEET_ID, GOOGLE_CREDENTIALS_FILE

# Inicializar modelo de OpenAI
llm = ChatOpenAI(model="gpt-4o", api_key=OPENAI_API_KEY)


@tool
def analizar_boleta(image_path: str) -> dict:
    """
    Analiza una imagen de boleta/factura y extrae la información estructurada.
    
    Args:
        image_path: Ruta local del archivo de imagen descargado
        
    Returns:
        dict con: fecha, monto, glosa, proveedor, ruc, metodo_pago
    """
    print(f"🔍 Analizando imagen: {image_path}")
    
    # Leer imagen y convertir a base64
    with open(image_path, "rb") as image_file:
        image_data = base64.b64encode(image_file.read()).decode('utf-8')
    
    # Determinar el MIME type
    mime_type = "image/jpeg" if image_path.lower().endswith(('.jpg', '.jpeg')) else "image/png"
    
    # Prompt para extracción
    prompt = """
    Extrae la información de esta boleta o factura en Perú y responde en formato JSON con los siguientes campos si están disponibles:
    
    - fecha (formato dd-mm-yyyy)
    - monto (solo el número, sin puntos ni comas)
    - glosa (descripción del gasto)
    - proveedor (nombre del comercio)
    - ruc (número de RUC)
    - metodo_pago (efectivo, tarjeta de crédito o tarjeta de débito)
    
    Solo responde con el JSON válido, sin bloques de código.
    """
    
    # Crear mensaje con imagen
    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{image_data}"
                }
            }
        ]
    )
    
    # Llamar a OpenAI Vision
    response = llm.invoke([message])
    
    # Limpiar respuesta (por si viene con ```json```)
    content = response.content.strip()
    if content.startswith("```json"):
        content = content.replace("```json", "").replace("```", "").strip()
    
    # Parsear JSON
    try:
        data = json.loads(content)
        print(f"✅ Datos extraídos: {data}")
        return data
    except json.JSONDecodeError as e:
        print(f"❌ Error parseando JSON: {e}")
        return {"error": f"No se pudo parsear la respuesta: {content}"}


@tool
def registrar_en_sheets(datos: dict) -> str:
    """
    Registra un gasto en Google Sheets.
    
    Args:
        datos: Dict con fecha, glosa, monto, proveedor, ruc, metodo_pago
        
    Returns:
        Mensaje de confirmación
    """
    print(f"📝 Registrando en Google Sheets: {datos}")
    
    try:
        # Autenticar con Google Sheets API
        scopes = ['https://www.googleapis.com/auth/spreadsheets']
        creds = Credentials.from_service_account_file(
            GOOGLE_CREDENTIALS_FILE, 
            scopes=scopes
        )
        service = build('sheets', 'v4', credentials=creds)
        
        # Preparar fila de datos
        row = [
            datos.get('fecha', 'No proporcionado'),
            datos.get('glosa', 'No proporcionado'),
            datos.get('monto', 'No proporcionado'),
            datos.get('proveedor', 'No proporcionado'),
            datos.get('ruc', 'No proporcionado'),
            datos.get('metodo_pago', 'No proporcionado')
        ]
        
        # Escribir en la hoja
        body = {'values': [row]}
        result = service.spreadsheets().values().append(
            spreadsheetId=GOOGLE_SHEET_ID,
            range='Hoja 1!A:F',  # Ajusta el rango según tu sheet
            valueInputOption='RAW',
            body=body
        ).execute()
        
        print(f"✅ Fila agregada: {result.get('updates')}")
        return f"✅ Gasto registrado exitosamente en Google Sheets"
        
    except Exception as e:
        error_msg = f"❌ Error al escribir en Google Sheets: {str(e)}"
        print(error_msg)
        return error_msg


# Lista de tools para el agente
tools_list = [analizar_boleta, registrar_en_sheets]