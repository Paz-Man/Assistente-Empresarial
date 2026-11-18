
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastmcp import FastMCP


# 1. Cargar la configuración del proyecto
RUTA_ENV = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(RUTA_ENV)


# 2. Crear el servidor MCP
mcp = FastMCP("AsistenteEmpresarial")


# 3. Función común para conectar con PostgreSQL
def conectar_bd():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=5,
        options="-c default_transaction_read_only=on"
    )


# 4. Primera herramienta: contar contactos
@mcp.tool
def contar_contactos() -> int:
    """Devuelve el número total de contactos registrados."""

    with conectar_bd() as conn:
        resultado = conn.execute(
            "SELECT COUNT(*) FROM editran.contacts"
        ).fetchone()

    return resultado[0]


# 5. Segunda herramienta: listar contactos
@mcp.tool
def listar_contactos() -> list[str]:
    """
    Devuelve únicamente los nombres de los contactos.
    """

    with conectar_bd() as conn:
        resultados = conn.execute("""
            SELECT name
            FROM editran.contacts
            ORDER BY name
        """).fetchall()

    return [fila[0] for fila in resultados]

    # Eliminado código duplicado que no se utiliza


# 6. Obtener un contacto concreto
@mcp.tool
def obtener_contacto(nombre: str) -> dict:
    """
    Devuelve la información completa de un contacto.
    Permite búsqueda parcial por nombre.
    """

    print(">>> EJECUTANDO NUEVA VERSION obtener_contacto")

    with conectar_bd() as conn:

        contactos = conn.execute("""
            SELECT
                id,
                name,
                version,
                os
            FROM editran.contacts
            WHERE UPPER(name) LIKE UPPER(%s)
            ORDER BY name
        """, (f"%{nombre}%",)).fetchall()

        if len(contactos) == 0:
            return {
                "encontrado": False,
                "mensaje": f"No existe ningún contacto para '{nombre}'"
            }

        if len(contactos) > 1:
            return {
                "encontrado": False,
                "multiples_coincidencias": True,
                "contactos": [fila[1] for fila in contactos]
            }

        contacto = contactos[0]

        ips = conn.execute("""
            SELECT
                ip_address,
                port
            FROM editran.remote_ips
            WHERE contact_id = %s
            ORDER BY ip_address
        """, (contacto[0],)).fetchall()

        remotos = conn.execute("""
            SELECT
                name,
                code
            FROM editran.remote_codes
            WHERE contact_id = %s
            ORDER BY code
        """, (contacto[0],)).fetchall()

    print(">>> IPS:", ips)
    print(">>> REMOTOS:", remotos)

    return {
    "encontrado": True,
    "nombre": contacto[1],
    "version": contacto[2],
    "sistema_operativo": contacto[3] or "No informado",
    "numero_ips": len(ips),
    "ips": [
        {
            "ip": fila[0],
            "puerto": fila[1]
        }
        for fila in ips
    ],
    "numero_remotos": len(remotos),
    "remotos": [
        {
            "nombre": fila[0],
            "codigo": fila[1]
        }
        for fila in remotos
    ]
}
# 7. Obtener canales de un contacto
@mcp.tool
def obtener_canales_contacto(nombre: str) -> dict:
    """
    Devuelve los canales asociados a un contacto.
    Permite búsqueda parcial por nombre.
    """

    with conectar_bd() as conn:

        contactos = conn.execute("""
            SELECT
                id,
                name
            FROM editran.contacts
            WHERE UPPER(name) LIKE UPPER(%s)
            ORDER BY name
        """, (f"%{nombre}%",)).fetchall()

        if len(contactos) == 0:
            return {
                "encontrado": False,
                "mensaje": f"No existe ningún contacto para '{nombre}'"
            }

        if len(contactos) > 1:
            return {
                "encontrado": False,
                "multiples_coincidencias": True,
                "contactos": [fila[1] for fila in contactos]
            }

        contacto = contactos[0]

        canales = conn.execute("""
            SELECT
                name,
                core_name,
                direction,
                deactivate_channel
            FROM editran.channels
            WHERE contact_id = %s
            ORDER BY name
        """, (contacto[0],)).fetchall()

    return {
        "encontrado": True,
        "contacto": contacto[1],
        "numero_canales": len(canales),
        "canales": [
            {
                "nombre": fila[0],
                "core_name": fila[1],
                "direccion": str(fila[2]),
                "estado": "DESACTIVADO" if fila[3] else "ACTIVO"
            }
            for fila in canales
        ]
    }

# 8. Obtener configuración de seguridad de un canal
@mcp.tool
def obtener_seguridad_canal(core_name: str) -> dict:
    """
    Devuelve la configuración de seguridad de un canal.
    """

    with conectar_bd() as conn:

        resultado = conn.execute("""
            SELECT
                ch.name,
                ch.core_name,
                cs.cryptography,
                cs.version,
                cs.authentication_id,
                cs.confidentiality_id,
                cs.local_key,
                cs.remote_key
            FROM editran.channels ch
            JOIN editran.channels_security cs
                ON cs.channel_id = ch.id
            WHERE UPPER(ch.core_name) = UPPER(%s)
        """, (core_name,)).fetchone()

    if not resultado:
        return {
            "encontrado": False,
            "mensaje": f"No existe el canal '{core_name}'"
        }

    version = resultado[3]
    authentication_id = resultado[4]
    confidentiality_id = resultado[5]

    autenticacion = "DES"
    cifrado = "DESCONOCIDO"

    if version == "3.0":
        if authentication_id == 1:
            autenticacion = "DES"
        elif authentication_id == 2:
            autenticacion = "RSA"

        if confidentiality_id == 1:
            cifrado = "TDES-3"

    elif version == "4.0":
        if authentication_id == 3:
            autenticacion = "RSA"

        mapa_cifrado = {
            2: "TDES-3",
            3: "AES-128",
            4: "AES-192",
            5: "AES-256"
        }

        cifrado = mapa_cifrado.get(
            confidentiality_id,
            "DESCONOCIDO"
        )

    return {
        "encontrado": True,
        "canal": resultado[0],
        "core_name": resultado[1],
        "criptografia": "SI" if resultado[2] else "NO",
        "version": version,
        "autenticacion": autenticacion,
        "cifrado": cifrado,
        "local_key": resultado[6],
        "remote_key": resultado[7]
    }

# 9. Obtener directorios de un canal
@mcp.tool
def obtener_directorios_canal(core_name: str) -> dict:
    """
    Devuelve la configuración de directorios de un canal.
    """

    with conectar_bd() as conn:

        canal = conn.execute("""
            SELECT
                id,
                name,
                core_name
            FROM editran.channels
            WHERE UPPER(core_name) = UPPER(%s)
        """, (core_name,)).fetchone()

        if not canal:
            return {
                "encontrado": False,
                "mensaje": f"No existe el canal '{core_name}'"
            }

        directorios = conn.execute("""
            SELECT
                direction,
                file_path,
                compression,
                file_format
            FROM editran.channels_directories
            WHERE channel_id = %s
            ORDER BY direction
        """, (canal[0],)).fetchall()

    return {
        "encontrado": True,
        "canal": canal[1],
        "core_name": canal[2],
        "numero_directorios": len(directorios),
        "directorios": [
            {
                "tipo": fila[0],
                "ruta": fila[1],
                "compresion": "SI" if fila[2] else "NO",
                "formato": fila[3] if fila[3] else "NO INFORMADO"
            }
            for fila in directorios
        ]
    }

# 10. Iniciar el servidor MCP
if __name__ == "__main__":
    mcp.run(transport="stdio")
