import ollama

MODELO = "qwen-arreglado:latest"

print(f"Conectando con Ollama usando {MODELO}...")

try:
    respuesta = ollama.chat(
        model=MODELO,
        messages=[
            {
                "role": "user",
                "content": "Responde brevemente: ¿estás funcionando?"
            }
        ]
    )

    print("\nRespuesta de Ollama:")
    print(respuesta.message.content)

except Exception as error:
    print("\nError al conectar con Ollama:")
    print(error)