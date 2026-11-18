
import asyncio
import json
import sys
import re

import ollama
from fastmcp import Client
from fastmcp.client.transports import StdioTransport


# CONFIGURACION
MODELO = "qwen-arreglado-v2:latest"

RUTA_SERVIDOR = "mcp_server/server.py"


def limpiar_respuesta(texto):
    """
    Elimina el razonamiento interno delimitado por
    las etiquetas think de Qwen3.
    """
    if not texto:
        return ""

    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL
    )

    # Protección adicional si el bloque think no se cierra
    if "<think>" in texto:
        texto = texto.split("<think>", 1)[0]

    return texto.strip()


# HERRAMIENTAS MCP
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
    }
]


async def main():

    print("Iniciando asistente empresarial...")

    transporte = StdioTransport(
        command=sys.executable,
        args=[RUTA_SERVIDOR]
    )

    async with Client(transporte) as cliente:

        print("Servidor MCP conectado.")
        print("Modelo:", MODELO)

        mensajes = [
            {
                "role": "system",
                "content": (
                    "Eres un asistente empresarial profesional. "
                    "Responde siempre en español. "
                    "Sé breve, claro y directo. "
                    "No incluyas razonamientos internos ni análisis. "
                    "Cuando necesites información empresarial, "
                    "consulta las herramientas disponibles. "
                    "Utiliza exclusivamente los datos obtenidos "
                    "de esas herramientas. "
                    "No inventes información. "
                    "Presenta los resultados mediante listas o tablas "
                    "cuando resulte útil."
                )
            }
        ]

        print("\nAsistente preparado.")
        print("Escribe 'salir' para terminar.\n")

        while True:

            pregunta = input("Tu pregunta: ").strip()

            if pregunta.lower() == "salir":
                print("Cerrando asistente.")
                break

            if not pregunta:
                continue

            mensajes.append({
                "role": "user",
                "content": pregunta
            })

            # CONSULTAR A QWEN
            respuesta = ollama.chat(
                model=MODELO,
                messages=mensajes,
                tools=HERRAMIENTAS,
                think=False
            )

            # PROCESAR SOLICITUDES DE HERRAMIENTAS
            while respuesta.message.tool_calls:

                # Guardar la respuesta del asistente con sus llamadas
                mensajes.append({
                    "role": "assistant",
                    "content": respuesta.message.content or "",
                    "tool_calls": respuesta.message.tool_calls
                })

                for llamada in respuesta.message.tool_calls:

                    nombre = llamada.function.name
                    argumentos = llamada.function.arguments

                    print(f"\nEjecutando herramienta: {nombre}")

                    resultado = await cliente.call_tool(
                        nombre,
                        argumentos
                    )

                    if resultado.is_error:
                        contenido = "Error al ejecutar la herramienta."
                    else:
                        contenido = json.dumps(
                            resultado.data,
                            ensure_ascii=False
                        )

                    mensajes.append({
                        "role": "tool",
                        "tool_name": nombre,
                        "content": contenido
                    })

                # DEVOLVER EL RESULTADO A QWEN
                respuesta = ollama.chat(
                    model=MODELO,
                    messages=mensajes,
                    tools=HERRAMIENTAS,
                    think=False
                )

            # LIMPIAR Y MOSTRAR LA RESPUESTA FINAL
            respuesta_final = limpiar_respuesta(
                respuesta.message.content or ""
            )

            mensajes.append({
                "role": "assistant",
                "content": respuesta_final
            })

            print("\nAsistente:", respuesta_final)
            print()


if __name__ == "__main__":
    asyncio.run(main())
