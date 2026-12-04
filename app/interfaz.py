import sys
import asyncio
from html import escape
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QTextBrowser,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem
)

from PySide6.QtCore import Qt, QThread, Signal

from app.asistente_backend import AsistenteBackend


class TrabajadorConsulta(QThread):

    respuesta_lista = Signal(str)
    error = Signal(str)

    def __init__(self, asistente, pregunta):
        super().__init__()
        self.asistente = asistente
        self.pregunta = pregunta

    async def consultar(self):

        await self.asistente.conectar()

        try:
            return await self.asistente.preguntar(
                self.pregunta
            )
        finally:
            await self.asistente.desconectar()

    def run(self):

        try:
            respuesta = asyncio.run(self.consultar())
            self.respuesta_lista.emit(respuesta)

        except Exception as error:
            self.error.emit(str(error))


class VentanaPrincipal(QWidget):

    def __init__(self):
        super().__init__()

        self.asistente = AsistenteBackend()
        self.trabajador = None

        self.setWindowTitle("Asistente Empresarial")
        self.resize(1000, 700)
        self.setMinimumSize(750, 500)

        self.setStyleSheet("""
            QWidget {
                background-color: #F5F7FA;
                color: #263238;
                font-family: Segoe UI;
                font-size: 14px;
            }

            QLabel#titulo {
                font-size: 23px;
                font-weight: bold;
                color: #183153;
            }

            QLabel#estado {
                color: #26865B;
                font-size: 12px;
            }

            QTextBrowser {
                background-color: white;
                border: 1px solid #DCE3EA;
                border-radius: 10px;
                padding: 15px;
                font-size: 14px;
            }

            QLineEdit {
                background-color: white;
                border: 1px solid #CCD6E0;
                border-radius: 8px;
                padding: 12px;
                font-size: 14px;
            }

            QLineEdit:focus {
                border: 1px solid #3478C8;
            }

            QPushButton {
                background-color: #3478C8;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #2865AD;
            }

            QPushButton:disabled {
                background-color: #AAB8C7;
            }
        """)

        # Cabecera
        titulo = QLabel("Asistente Empresarial")
        titulo.setObjectName("titulo")

        self.estado = QLabel("● Interfaz iniciada")
        self.estado.setObjectName("estado")

        cabecera = QHBoxLayout()
        cabecera.addWidget(titulo)
        cabecera.addStretch()
        cabecera.addWidget(self.estado)

        # Panel lateral de conversaciones

        self.lista_conversaciones = QListWidget()
        self.lista_conversaciones.setMaximumWidth(280)
        self.lista_conversaciones.itemClicked.connect(
        self.cargar_conversacion
        )

       

        for conversacion in self.asistente.obtener_conversaciones():

            item = QListWidgetItem(
                conversacion["titulo"]
            )

            item.setData(
                Qt.UserRole,
                conversacion["id"]
            )

            self.lista_conversaciones.addItem(item)

        # Área de conversación
        self.conversacion = QTextBrowser()
        self.conversacion.setOpenExternalLinks(True)
        self.conversacion.setHtml("""
            <p style="color:#3478C8; font-weight:bold;">
                Asistente Empresarial
            </p>
            <p>Bienvenido. ¿En qué puedo ayudarte?</p>
        """)

        # Zona de escritura
        self.entrada = QLineEdit()
        self.entrada.setPlaceholderText(
            "Escribe aquí tu pregunta..."
        )
        self.entrada.returnPressed.connect(
            self.enviar_mensaje
        )

        self.boton_enviar = QPushButton("Enviar")
        self.boton_enviar.clicked.connect(
            self.enviar_mensaje
        )

        zona_entrada = QHBoxLayout()
        zona_entrada.addWidget(self.entrada)
        zona_entrada.addWidget(self.boton_enviar)
        

        # Diseño principal
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(18)

        layout.addLayout(cabecera)
        zona_central = QHBoxLayout()

        zona_central.addWidget(
            self.lista_conversaciones
        )

        zona_central.addWidget(
            self.conversacion,
            1
)
        layout.addLayout(zona_central,1)
        layout.addLayout(zona_entrada)
        

        self.setLayout(layout)

    def agregar_mensaje(self, remitente, texto, usuario=False):

        texto_seguro = escape(texto)

        if usuario:
            color_fondo = "#E5F0FF"
            color_nombre = "#183153"
        else:
            color_fondo = "#F0F2F5"
            color_nombre = "#3478C8"

        self.conversacion.append(
            f"""
            <table width="100%" cellspacing="0" cellpadding="5">
                <tr>
                    <td align="{'right' if usuario else 'left'}">
                        <table cellspacing="0" cellpadding="10">
                            <tr>
                                <td bgcolor="{color_fondo}">
                                    <b style="color:{color_nombre};">
                                        {remitente}
                                    </b><br/>
                                    {texto_seguro}
                                </td>
                            </tr>
                        </table>
                    </td>
                </tr>
            </table>
            """
        )

        barra = self.conversacion.verticalScrollBar()
        barra.setValue(barra.maximum())

    def enviar_mensaje(self):

        mensaje = self.entrada.text().strip()

        if not mensaje:
            return

        self.agregar_mensaje("Tú", mensaje, usuario=True)

        self.entrada.clear()
        self.entrada.setEnabled(False)
        self.boton_enviar.setEnabled(False)

        self.estado.setText("● Consultando al asistente...")

        self.trabajador = TrabajadorConsulta(
            self.asistente,
            mensaje
        )

        self.trabajador.respuesta_lista.connect(
            self.mostrar_respuesta
        )

        self.trabajador.error.connect(
            self.mostrar_error
        )

        self.trabajador.finished.connect(
            self.finalizar_consulta
        )

        self.trabajador.start()

    def mostrar_respuesta(self, respuesta):

        self.agregar_mensaje(
            "Asistente",
            respuesta
        )

    def mostrar_error(self, mensaje):

        self.agregar_mensaje(
            "Error",
            mensaje
        )

        self.estado.setText("● Error en la consulta")

    def finalizar_consulta(self):

        self.entrada.setEnabled(True)
        self.boton_enviar.setEnabled(True)
        self.entrada.setFocus()

        if self.estado.text() != "● Error en la consulta":
            self.estado.setText("● Preparado")

        self.trabajador = None

    def cargar_conversacion(self, item):

        id_conversacion = item.data(
            Qt.UserRole
        )

        self.asistente.cargar_conversacion(
            id_conversacion
        )

        self.conversacion.clear()

        for mensaje in self.asistente.mensajes:

            if mensaje["role"] == "system":
                continue

            self.agregar_mensaje(
                "Tú" if mensaje["role"] == "user"
                else "Asistente",
                mensaje["content"],
                usuario=(
                    mensaje["role"] == "user"
                )
            )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    ventana = VentanaPrincipal()
    ventana.show()

    sys.exit(app.exec())
