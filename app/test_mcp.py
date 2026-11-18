
import asyncio
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_SERVIDOR = RUTA_PROYECTO / "mcp_server" / "server.py"


async def main():

    print("Conectando con el servidor MCP...")

    transporte = StdioTransport(
        command="python",
        args=[str(RUTA_SERVIDOR)]
    )

    async with Client(transporte) as cliente:

        print("\nServidor MCP conectado correctamente.")

        herramientas = await cliente.list_tools()

        print("\nHerramientas disponibles:")

        for herramienta in herramientas:
            print("-", herramienta.name)

        print("\nConsultando número de contactos...")

        resultado = await cliente.call_tool(
            "contar_contactos",
            {}
        )

        print("Resultado:", resultado)

        print("\nConsultando listado de contactos...")

        resultado = await cliente.call_tool(
            "listar_contactos",
            {}
        )
        print("Resultado:", resultado)

        
        print("\nConsultando un contacto concreto...")

        resultado = await cliente.call_tool(
            "obtener_contacto",
            {
                "nombre": "IBERCAJA"
            }
        )

        print("Resultado:", resultado)
        print("\nConsultando canales de un contacto concreto...")
        
        resultado = await cliente.call_tool(
            "obtener_canales_contacto",
            {
                "nombre": "IBERCAJA"
            }
        )
 
        print("Resultado:", resultado)

        print("\nConsultando configuración de seguridad de un canal...")

        resultado = await cliente.call_tool(
            "obtener_seguridad_canal",
         {
             "core_name": "000089260-000020850-FASE12"
         }
)
        print("Resultado:", resultado)
        print("\nConsultando directorios de un canal...")

        resultado = await cliente.call_tool(
            "obtener_directorios_canal",
         {
             "core_name": "000089260-000020850-FASE12"
         }
)
        print("Resultado:", resultado)

      

if __name__ == "__main__":
    asyncio.run(main())
