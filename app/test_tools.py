
import ollama

MODELO = "qwen-arreglado:latest"

def consultar_contactos():
    """Devuelve el número de contactos de prueba."""
    return "Hay 4 contactos registrados."


print("Probando Tool Calling con Qwen...")

try:
    respuesta = ollama.chat(
        model=MODELO,
        messages=[
            {
                "role": "user",
                "content": "¿Cuántos contactos tenemos registrados? "
                           "Utiliza la herramienta consultar_contactos."
            }
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "consultar_contactos",
                    "description": "Consulta el número de contactos registrados.",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
    )

    print("\nRespuesta del modelo:")
    print(respuesta.message)

    if respuesta.message.tool_calls:
        print("\n¡El modelo ha solicitado ejecutar una herramienta!")
    else:
        print("\nEl modelo no ha solicitado ninguna herramienta.")

except Exception as error:
    print("\nError:")
    print(error)
