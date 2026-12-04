
import asyncio

from app import asistente
from app.asistente_backend import AsistenteBackend


async def main():

    asistente = AsistenteBackend()

    try:
        print("Conectando con MCP...")
        await asistente.conectar()
        print("\nConversaciones:")

        for c in asistente.obtener_conversaciones():
            print(c)

        asistente.cargar_conversacion(2)

        print(asistente.mensajes)
        print("Conexión establecida.")

        asistente.nueva_conversacion()

        print(asistente.id_conversacion)
        print(asistente.mensajes)


    finally:
        await asistente.desconectar()
        print("\nConexión cerrada.")


if __name__ == "__main__":
    asyncio.run(main())
