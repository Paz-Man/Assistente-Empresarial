
import asyncio
import json
import re
import sys
import os
import psycopg
import ollama
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from pathlib import Path
from dotenv import load_dotenv

MODELO = "qwen2.5:7b"
RUTA_SERVIDOR = "mcp_server/server.py"
load_dotenv()

HERRAMIENTAS = [
    {
        "type": "function",
        "function": {
            "name": "contar_contactos",
            "description": "Cuenta los contactos registrados en PostgreSQL.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "listar_contactos",
            "description": "Obtiene el listado de contactos con su version y sistema operativo.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "obtener_contacto",
            "description": (
                "Obtiene toda la información de un contacto. "
                "Devuelve nombre, versión, sistema operativo, "
                "IPs y códigos remotos."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {
                        "type": "string",
                        "description": (
                            "Nombre completo o parcial del contacto."
                        )
                    }
                },
                "required": ["nombre"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "obtener_canales_contacto",
        "description": (
            "Obtiene los canales asociados a un contacto. "
            "Devuelve el listado de canales, su nombre, core_name, "
            "dirección y estado."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "nombre": {
                    "type": "string",
                    "description": (
                        "Nombre completo o parcial del contacto."
                    )
                }
            },
            "required": ["nombre"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "obtener_seguridad_canal",
        "description": (
            "Obtiene la configuración de seguridad de un canal. "
            "Devuelve criptografía, versión de seguridad, "
            "autenticación, cifrado, clave local y clave remota."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "core_name": {
                    "type": "string",
                    "description": (
                        "Core name único del canal."
                    )
                }
            },
            "required": ["core_name"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "obtener_directorios_canal",
        "description": (
            "Obtiene los directorios de emisión y recepción "
            "de un canal. Devuelve rutas, compresión y formato."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "core_name": {
                    "type": "string",
                    "description": (
                        "Core name único del canal."
                    )
                }
            },
            "required": ["core_name"]
        }
    }
}


]


def limpiar_respuesta(texto):
    if not texto:
        return ""

    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL
    )

    if "<think>" in texto:
        texto = texto.split("<think>", 1)[0]

    return texto.strip()


class AsistenteBackend:

    def __init__(self):
        self.cliente = None
        self.transporte = None
        self.id_conversacion = None
        self.mensajes = [
            {
                "role": "system",
                "content": (
                    
                    "Eres un asistente empresarial profesional. "
                    "Tu idioma de comunicación es exclusivamente el español. "
                    "Todas tus respuestas deben estar íntegramente en español. "
                    "No utilices caracteres, palabras ni frases de otros idiomas, "
                    "incluido el chino, japonés o coreano. "
                    "Si recibes información en otro idioma, tradúcela al español "
                    "antes de responder. "
                    "Utiliza un lenguaje natural, claro y profesional. "
                    "Sé breve y directo. "
                    "No incluyas razonamientos internos ni análisis. "
                    "Cuando el usuario pregunte por contactos, clientes, "
                    "versiones, sistemas operativos, direcciones IP o códigos remotos, "
                    "debes utilizar obligatoriamente las herramientas disponibles. "
                    
                    "No inventes datos empresariales. "
                    
                    "Si el usuario pregunta por un contacto concreto como "
                    "'IBERCAJA', 'INDRA', 'ABANCA' o similares, "
                    "utiliza la herramienta obtener_contacto. "
                    
                    "Si el usuario pregunta cuántos contactos existen, "
                    "utiliza la herramienta contar_contactos. "
                    
                    "Si el usuario pregunta qué contactos existen, "
                    "utiliza la herramienta listar_contactos. "

                    "Si el usuario pregunta por canales de un contacto, "
                    "utiliza la herramienta obtener_canales_contacto. "

                    "Si el usuario pregunta por la seguridad de un canal, "
                    "criptografía, cifrado, autenticación, clave local o clave remota, "
                    "utiliza la herramienta obtener_seguridad_canal. "
                    "No indiques que ocultas información por seguridad "
                    "si la herramienta devuelve un valor. "

                    "Limítate a mostrar los datos obtenidos de la herramienta. "

                    "Si el valor de una propiedad es '?' o está vacío, "
                    "indica que no está informado. "

                    "Si el usuario pregunta por directorios, rutas, recepción de ficheros, "
                    "emisión de ficheros, ubicación de archivos o configuración de directorios "
                    "de un canal, utiliza la herramienta obtener_directorios_canal. "

                )
            }
        ]

    async def conectar(self):

        self.transporte = StdioTransport(
        command=sys.executable,
        args=[RUTA_SERVIDOR]
        )

        self.cliente = Client(self.transporte)
        await self.cliente.__aenter__()

        if self.cargar_ultima_conversacion():

            self.cargar_mensajes_conversacion()

            print(
                f"Conversación cargada: {self.id_conversacion}"
            )

            print(
                f"Mensajes recuperados: {len(self.mensajes) - 1}"
            )

        else:

            self.crear_conversacion()

            print(
                f"Conversación creada: {self.id_conversacion}"
            )
    

    async def desconectar(self):

        if self.cliente is not None:
            await self.cliente.__aexit__(None, None, None)
            self.cliente = None

    async def preguntar(self, pregunta):

        self.mensajes.append({
            "role": "user",
            "content": pregunta
        })
        self.guardar_mensaje(
            "user",
            pregunta
        )
        self.actualizar_titulo_conversacion(
            pregunta[:200]
        )

        respuesta = await asyncio.to_thread(
            ollama.chat,
            model=MODELO,
            messages=self.mensajes,
            tools=HERRAMIENTAS,
            think=False,
            options={
        "temperature": 0.2
        }       
      )
        print("TOOL CALLS:", respuesta.message.tool_calls)
        print("CONTENT:", respuesta.message.content)
      

        while respuesta.message.tool_calls:

            self.mensajes.append({
                "role": "assistant",
                "content": respuesta.message.content or "",
                "tool_calls": respuesta.message.tool_calls
            })

            for llamada in respuesta.message.tool_calls:

                nombre = llamada.function.name
                argumentos = llamada.function.arguments

                resultado = await self.cliente.call_tool(
                    nombre,
                    argumentos
                )
                print("\nTOOL:", nombre)
                print("ARGUMENTOS:", argumentos)
                print("RESULTADO MCP:", resultado.data)

                if resultado.is_error:
                    contenido = "Error al ejecutar la herramienta."
                else:
                    contenido = json.dumps(
                        resultado.data,
                        ensure_ascii=False
                    )

                self.mensajes.append({
                    "role": "tool",
                    "tool_name": nombre,
                    "content": contenido
                })

            respuesta = await asyncio.to_thread(
                ollama.chat,
                model=MODELO,
                messages=self.mensajes,
                tools=HERRAMIENTAS,
                think=False
            )

        respuesta_final = limpiar_respuesta(
            respuesta.message.content or ""
        )

        self.mensajes.append({
            "role": "assistant",
            "content": respuesta_final
        })

        self.guardar_mensaje(
            "assistant",
            respuesta_final
        )

        return respuesta_final

    
    def crear_conversacion(self):

   

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO assistant.conversaciones (
                            titulo
                        )
                        VALUES (
                            %s
                        )
                        RETURNING id
                    """, ("Nueva conversación",))

                    self.id_conversacion = cur.fetchone()[0]

                conn.commit()

        finally:
                conn.close()

    def guardar_mensaje(self, rol, contenido):
        """Guarda un mensaje en la conversación actual."""

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
            with conn.cursor() as cur:

                cur.execute("""
                    INSERT INTO assistant.mensajes (
                        conversacion_id,
                        rol,
                        contenido
                    )
                    VALUES (
                        %s,
                        %s,
                        %s
                    )
                """, (
                    self.id_conversacion,
                    rol,
                    contenido
                ))
                cur.execute("""
                    UPDATE assistant.conversaciones
                    SET fecha_actualizacion = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (self.id_conversacion,))

            conn.commit()

        finally:
            conn.close()
    def cargar_ultima_conversacion(self):
        """Carga la última conversación existente."""

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT id
                    FROM assistant.conversaciones
                    ORDER BY fecha_actualizacion DESC
                    LIMIT 1
                """)

                fila = cur.fetchone()

                if fila:
                    self.id_conversacion = fila[0]
                    return True

                return False

        finally:
           conn.close()

    def cargar_mensajes_conversacion(self):
        """Carga los mensajes de la conversación actual."""

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        rol,
                        contenido
                    FROM assistant.mensajes
                    WHERE conversacion_id = %s
                    ORDER BY id
                """, (self.id_conversacion,))

                filas = cur.fetchall()

            for rol, contenido in filas:

                self.mensajes.append({
                    "role": rol,
                    "content": contenido
                })

        finally:
            conn.close()

    def actualizar_titulo_conversacion(self, titulo):
        """Actualiza el título de la conversación actual."""

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
            with conn.cursor() as cur:

                cur.execute("""
                    UPDATE assistant.conversaciones
                    SET titulo = %s
                    WHERE id = %s
                """, (
                    titulo,
                    self.id_conversacion
                ))

            conn.commit()

        finally:
            conn.close()
    def obtener_conversaciones(self):
        """Obtiene la lista de conversaciones existentes."""

        conn = psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )

        try:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        id,
                        titulo,
                        fecha_actualizacion
                    FROM assistant.conversaciones
                    ORDER BY fecha_actualizacion DESC
                """)

                filas = cur.fetchall()

            return [
                {
                    "id": fila[0],
                    "titulo": fila[1],
                    "fecha_actualizacion": fila[2]
                }
                for fila in filas
            ]

        finally:
            conn.close()

    def cargar_conversacion(self, id_conversacion):

        """Carga una conversación existente y sus mensajes.""" 
            
        self.id_conversacion = id_conversacion

        self.mensajes = [
                {
                    "role": "system",
                    "content": (
                        "Eres un asistente empresarial profesional. "
                        # aquí deja exactamente el mismo prompt
                        # que ya tienes actualmente
                    )
                }
            ]

        self.cargar_mensajes_conversacion()

        print(
                f"Conversación cargada manualmente: "
                f"{self.id_conversacion}"
         )

        print(
                f"Mensajes recuperados: "
                f"{len(self.mensajes) - 1}"
            )
    def nueva_conversacion(self):
        """Crea una nueva conversación y la inicializa con el mensaje del sistema."""
        # 1. Limpia los mensajes actuales
        # 2. Mantiene únicamente el mensaje system
        # 3. Crea un nuevo registro en assistant.conversaciones
        # 4. Obtiene un nuevo id_conversacion

        self.id_conversacion = None

        self.mensajes = [
            {
                "role": "system",
                "content": (
                    "Eres un asistente empresarial profesional. "
                    # reutiliza exactamente el mismo prompt
                    # que ya tienes actualmente
                )
            }
        ]

        self.crear_conversacion()

        print(
            f"Nueva conversación creada: "
            f"{self.id_conversacion}"
        )