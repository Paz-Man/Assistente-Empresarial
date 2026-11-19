
import asyncio

from app.asistente_backend import AsistenteBackend


async def main():

    asistente = AsistenteBackend()

    try:
        print("Conectando con MCP...")
        await asistente.conectar()
        print("Conexión establecida.")

        print("\nConsultando al asistente...")
        respuesta = await asistente.preguntar(
            "¿Cual es mi color favorito?"
        )

        print("\nRespuesta del asistente:")
        print(respuesta)

    finally:
        await asistente.desconectar()
        print("\nConexión cerrada.")


if __name__ == "__main__":
    asyncio.run(main())
