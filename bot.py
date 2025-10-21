# bot.py
"""
Bot de Telegram con Agente ReAct de LangChain
"""
import os
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from langchain.agents import AgentExecutor, create_react_agent
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from config import TELEGRAM_TOKEN, OPENAI_API_KEY, SYSTEM_PROMPT
from tools import tools_list

# Inicializar LLM
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=OPENAI_API_KEY)

# Crear prompt para el agente ReAct
react_prompt = PromptTemplate.from_template("""
{system_prompt}

TOOLS:
------
Tienes acceso a las siguientes herramientas:

{tools}

FORMATO DE USO:
Para usar una herramienta, utiliza este formato exacto:
```
Thought: [Tu razonamiento sobre qué hacer]
Action: [nombre de la herramienta]
Action Input: [input para la herramienta]
Observation: [resultado de la herramienta]
```

Cuando tengas la respuesta final:
```
Thought: Ya tengo toda la información necesaria
Final Answer: [respuesta para el usuario]
```

CONVERSACIÓN ACTUAL:
{chat_history}

Usuario: {input}

{agent_scratchpad}
""")

# Crear el agente ReAct
agent = create_react_agent(
    llm=llm,
    tools=tools_list,
    prompt=react_prompt.partial(system_prompt=SYSTEM_PROMPT)
)

agent_executor = AgentExecutor(
    agent=agent,
    tools=tools_list,
    verbose=True,  # Ver el razonamiento del agente
    handle_parsing_errors=True,
    max_iterations=5
)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Maneja fotos enviadas por Telegram
    """
    print("📸 Foto recibida")
    
    # Obtener la foto de mayor calidad
    photo = update.message.photo[-1]
    
    # Descargar foto
    file = await context.bot.get_file(photo.file_id)
    image_path = f"temp_boleta_{update.message.chat_id}.jpg"
    await file.download_to_drive(image_path)
    
    print(f"✅ Imagen descargada: {image_path}")
    
    # Enviar mensaje de "procesando"
    await update.message.reply_text("🔄 Analizando tu boleta...")
    
    try:
        # Ejecutar el agente ReAct
        result = agent_executor.invoke({
            "input": f"Analiza la imagen ubicada en '{image_path}', extrae los datos y regístralos en Google Sheets. Luego dame un resumen amigable.",
            "chat_history": ""
        })
        
        # Enviar respuesta al usuario
        response = result["output"]
        await update.message.reply_text(response)
        
    except Exception as e:
        error_msg = f"❌ Error procesando la boleta: {str(e)}"
        print(error_msg)
        await update.message.reply_text(error_msg)
    
    finally:
        # Limpiar archivo temporal
        if os.path.exists(image_path):
            os.remove(image_path)
            print(f"🗑️ Archivo temporal eliminado: {image_path}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Maneja mensajes de texto (para comandos o dudas)
    """
    await update.message.reply_text(
        "👋 ¡Hola! Soy Luzia, tu asistente de gastos.\n\n"
        "📸 Envíame una foto de tu boleta o factura y la registraré automáticamente."
    )


def main():
    """
    Inicializa y ejecuta el bot
    """
    print("🤖 Iniciando bot de Telegram...")
    
    # Crear aplicación
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Handlers
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    print("✅ Bot listo. Esperando mensajes...")
    
    # Ejecutar bot
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()