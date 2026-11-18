
import os
import psycopg
from dotenv import load_dotenv

# Cargar las credenciales del archivo .env
load_dotenv()

def probar_conexion():

    try:
        print("Conectando con PostgreSQL...")

        with psycopg.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            connect_timeout=5
        ) as conn:

            print("¡Conexión establecida correctamente!")

            # Comprobar que la sesión es de solo lectura
            resultado = conn.execute(
                "SHOW transaction_read_only"
            ).fetchone()

            print("Solo lectura:", resultado[0])

            # Contar contactos
            resultado = conn.execute("""
                SELECT COUNT(*)
                FROM editran.contacts
            """).fetchone()

            print(f"Total de contactos: {resultado[0]}")

            # Mostrar los últimos cinco contactos
            resultado = conn.execute("""
            SELECT id, name
            FROM editran.contacts
             ORDER BY name
            """).fetchall()

            print("\nContactos encontrados:")
            for contacto in resultado:
                print(contacto[1])  

    except Exception as error:
        print("ERROR DE CONEXIÓN:")
        print(error)


if __name__ == "__main__":
    probar_conexion()
