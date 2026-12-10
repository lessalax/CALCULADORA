import os
import sqlite3
from kivy.config import Config

if "ANDROID_ARGUMENT" not in os.environ:
    Config.set("graphics", "width", "360")
    Config.set("graphics", "height", "740")
    Config.set("graphics", "resizable", False)

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDIconButton
from kivymd.uix.list import MDList, TwoLineListItem
from kivy.uix.button import Button
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.core.window import Window

Window.clearcolor = (0, 0, 0, 1)


class BaseDatosCalculadora:

    def __init__(self, ruta):
        self.conexion = sqlite3.connect(ruta)
        self.cursor = self.conexion.cursor()
        self.crear_tabla()

    def crear_tabla(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operacion TEXT NOT NULL,
                resultado TEXT NOT NULL
            )
        """)
        self.conexion.commit()

    def guardar_operacion(self, operacion, resultado):
        self.cursor.execute("""
            INSERT INTO historial (operacion, resultado)
            VALUES (?, ?)
        """, (operacion, resultado))
        self.conexion.commit()

    def obtener_historial(self):
        self.cursor.execute("""
            SELECT id, operacion, resultado
            FROM historial
            ORDER BY id DESC
        """)
        return self.cursor.fetchall()

    def limpiar_historial(self):
        self.cursor.execute("DELETE FROM historial")
        self.conexion.commit()

    def cerrar(self):
        if self.conexion:
            self.conexion.close()


class BotonCircularIOS(RelativeLayout):
    """Botón circular estilo iOS que soporta texto o ícono vectorial (sin cuadros rotos)."""

    def __init__(self, color_normal, color_presionado, texto="", icono="", color_contenido=(1, 1, 1, 1), font_size="26sp", callback=None, **kwargs):
        super().__init__(**kwargs)
        self.color_normal = color_normal
        self.color_presionado = color_presionado
        self.color_contenido = color_contenido
        self.texto_valor = texto
        self.icono_valor = icono
        self.callback = callback

        with self.canvas.before:
            self.bg_color = Color(*self.color_normal)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(40)])

        self.btn = Button(
            text=texto if not icono else "",
            font_size=font_size,
            color=color_contenido,
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            size_hint=(1, 1)
        )
        self.btn.bind(state=self._cambiar_estado, on_release=self._al_soltar)
        self.add_widget(self.btn)

        if icono:
            self.icono_widget = MDIconButton(
                icon=icono,
                icon_size="26sp",
                theme_text_color="Custom",
                text_color=color_contenido,
                pos_hint={"center_x": 0.5, "center_y": 0.5},
                disabled=True
            )
            self.icono_widget.disabled_color = color_contenido
            self.add_widget(self.icono_widget)

        self.bind(pos=self._actualizar_forma, size=self._actualizar_forma)

    def _actualizar_forma(self, *args):
        radio = min(self.width, self.height) / 2.0
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.rect.radius = [radio]

    def _cambiar_estado(self, instance, state):
        self.bg_color.rgba = self.color_presionado if state == "down" else self.color_normal

    def _al_soltar(self, *args):
        if self.callback:
            self.callback(self)

    def fijar_activo_operador(self, activo):
        if activo:
            self.bg_color.rgba = (1, 1, 1, 1)
            self.btn.color = (1.0, 0.62, 0.04, 1)
        else:
            self.bg_color.rgba = self.color_normal
            self.btn.color = (1, 1, 1, 1)


class CalculadoraIPhoneApp(MDApp):

    COLOR_FONDO = (0, 0, 0, 1)
    COLOR_NUM_NORMAL = (0.20, 0.20, 0.20, 1)       # Gris oscuro iOS
    COLOR_NUM_PRESS = (0.45, 0.45, 0.45, 1)
    COLOR_FUNC_NORMAL = (0.65, 0.65, 0.65, 1)      # Gris claro iOS
    COLOR_FUNC_PRESS = (0.85, 0.85, 0.85, 1)
    COLOR_OP_NORMAL = (1.0, 0.62, 0.04, 1)         # Naranja iOS
    COLOR_OP_PRESS = (1.0, 0.78, 0.42, 1)

    def build(self):
        self.title = "Calculadora"
        self.theme_cls.theme_style = "Dark"

        ruta_bd = os.path.join(self.user_data_dir, "historial_ios.db")
        self.bd = BaseDatosCalculadora(ruta_bd)

        self.valor_actual = "0"
        self.primer_operando = None
        self.operador_pendiente = None
        self.reiniciar_pantalla = False
        self.mostrando_historial = False
        self.botones_operadores = {}

        self.principal = MDBoxLayout(
            orientation="vertical",
            md_bg_color=self.COLOR_FONDO,
            padding=[dp(14), dp(8), dp(14), dp(14)],
            spacing=dp(8)
        )

        # Barra superior estilo iOS 18 con acceso al historial
        cabecera = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42)
        )

        self.btn_historial = MDIconButton(
            icon="format-list-bulleted",
            icon_size="24sp",
            theme_text_color="Custom",
            text_color=self.COLOR_OP_NORMAL,
            on_release=lambda x: self.alternar_vista()
        )

        cabecera.add_widget(self.btn_historial)
        self.principal.add_widget(cabecera)

        self.vista_calc = self.crear_vista_calculadora()
        self.vista_hist = self.crear_vista_historial()

        self.principal.add_widget(self.vista_calc)
        return self.principal

    def crear_vista_calculadora(self):
        layout = MDBoxLayout(orientation="vertical", spacing=dp(10))

        # Visor superior proporcional (28% de la pantalla)
        visor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=0.28,
            padding=[dp(8), dp(2), dp(8), dp(4)],
            spacing=dp(2)
        )

        self.lbl_expresion = MDLabel(
            text="",
            halign="right",
            valign="bottom",
            theme_text_color="Custom",
            text_color=(0.55, 0.55, 0.57, 1),
            font_size="20sp",
            size_hint_y=0.32
        )

        self.lbl_pantalla = MDLabel(
            text="0",
            halign="right",
            valign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            font_size="58sp",
            size_hint_y=0.68
        )

        visor.add_widget(self.lbl_expresion)
        visor.add_widget(self.lbl_pantalla)
        layout.add_widget(visor)

        # Cuadrícula completa 4x5 (72% de la pantalla) con todas las opciones visibles
        teclado = MDGridLayout(
            cols=4,
            spacing=dp(10),
            size_hint_y=0.72
        )

        botones = [
            ("BORRAR", "func", "backspace-outline"),
            ("+/-",    "func", ""),
            ("%",      "func", ""),
            ("÷",      "op",   ""),

            ("7",      "num",  ""),
            ("8",      "num",  ""),
            ("9",      "num",  ""),
            ("×",      "op",   ""),

            ("4",      "num",  ""),
            ("5",      "num",  ""),
            ("6",      "num",  ""),
            ("-",      "op",   ""),

            ("1",      "num",  ""),
            ("2",      "num",  ""),
            ("3",      "num",  ""),
            ("+",      "op",   ""),

            ("AC",     "func", ""),
            ("0",      "num",  ""),
            (".",      "num",  ""),
            ("=",      "op",   "")
        ]

        for texto, tipo, icono in botones:
            if tipo == "num":
                c_norm, c_press, c_txt, f_sz = self.COLOR_NUM_NORMAL, self.COLOR_NUM_PRESS, (1, 1, 1, 1), "27sp"
            elif tipo == "func":
                c_norm, c_press, c_txt, f_sz = self.COLOR_FUNC_NORMAL, self.COLOR_FUNC_PRESS, (0, 0, 0, 1), "21sp"
            else:
                c_norm, c_press, c_txt, f_sz = self.COLOR_OP_NORMAL, self.COLOR_OP_PRESS, (1, 1, 1, 1), "28sp"

            btn = BotonCircularIOS(
                color_normal=c_norm,
                color_presionado=c_press,
                texto=texto,
                icono=icono,
                color_contenido=c_txt,
                font_size=f_sz,
                callback=self.al_presionar
            )
            if tipo == "op" and texto != "=":
                self.botones_operadores[texto] = btn
            teclado.add_widget(btn)

        layout.add_widget(teclado)
        return layout

    def crear_vista_historial(self):
        layout = MDBoxLayout(orientation="vertical", spacing=dp(8), padding=[dp(6), dp(4), dp(6), 0])

        encabezado = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44))

        titulo = MDLabel(
            text="Historial",
            font_size="24sp",
            bold=True,
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            valign="center"
        )

        btn_borrar = MDIconButton(
            icon="trash-can-outline",
            icon_size="24sp",
            theme_text_color="Custom",
            text_color=(1.0, 0.27, 0.23, 1),
            on_release=self.borrar_historial
        )

        encabezado.add_widget(titulo)
        encabezado.add_widget(btn_borrar)
        layout.add_widget(encabezado)

        scroll = ScrollView()
        self.lista_historial = MDList()
        scroll.add_widget(self.lista_historial)
        layout.add_widget(scroll)

        return layout

    def alternar_vista(self):
        if not self.mostrando_historial:
            self.principal.remove_widget(self.vista_calc)
            self.cargar_historial()
            self.principal.add_widget(self.vista_hist)
            self.btn_historial.icon = "calculator"
            self.mostrando_historial = True
        else:
            self.principal.remove_widget(self.vista_hist)
            self.principal.add_widget(self.vista_calc)
            self.btn_historial.icon = "format-list-bulleted"
            self.mostrando_historial = False

    def _marcar_operador_activo(self, simbolo=None):
        for op, btn in self.botones_operadores.items():
            btn.fijar_activo_operador(op == simbolo)

    def al_presionar(self, instancia):
        tecla = instancia.texto_valor

        if tecla in "0123456789":
            self._ingresar_digito(tecla)
        elif tecla == ".":
            self._ingresar_punto()
        elif tecla == "BORRAR":
            self._borrar_un_digito()
        elif tecla == "AC":
            self._limpiar_todo()
        elif tecla == "+/-":
            self._cambiar_signo()
        elif tecla == "%":
            self._porcentaje()
        elif tecla in ["+", "-", "×", "÷"]:
            self._seleccionar_operador(tecla)
        elif tecla == "=":
            self._calcular_igual()

    def _ingresar_digito(self, digito):
        self._marcar_operador_activo(None)
        if self.valor_actual == "Error" or self.reiniciar_pantalla:
            self.valor_actual = digito
            self.reiniciar_pantalla = False
        else:
            if self.valor_actual == "0":
                self.valor_actual = digito
            elif len(self.valor_actual.replace("-", "").replace(".", "")) < 12:
                self.valor_actual += digito
        self._actualizar_pantalla()

    def _ingresar_punto(self):
        self._marcar_operador_activo(None)
        if self.valor_actual == "Error" or self.reiniciar_pantalla:
            self.valor_actual = "0."
            self.reiniciar_pantalla = False
        elif "." not in self.valor_actual:
            self.valor_actual += "."
        self._actualizar_pantalla()

    def _borrar_un_digito(self):
        if self.valor_actual == "Error" or self.reiniciar_pantalla:
            self.valor_actual = "0"
            self.reiniciar_pantalla = False
        else:
            self.valor_actual = self.valor_actual[:-1]
            if self.valor_actual in ["", "-", "-0"]:
                self.valor_actual = "0"
        self._actualizar_pantalla()

    def _limpiar_todo(self):
        self.valor_actual = "0"
        self.primer_operando = None
        self.operador_pendiente = None
        self.reiniciar_pantalla = False
        self.lbl_expresion.text = ""
        self._marcar_operador_activo(None)
        self._actualizar_pantalla()

    def _cambiar_signo(self):
        if self.valor_actual in ["0", "Error"]:
            return
        if self.valor_actual.startswith("-"):
            self.valor_actual = self.valor_actual[1:]
        else:
            self.valor_actual = "-" + self.valor_actual
        self._actualizar_pantalla()

    def _porcentaje(self):
        if self.valor_actual == "Error":
            return
        try:
            num = float(self.valor_actual) / 100.0
            self.valor_actual = self._formatear_numero(num)
            self._actualizar_pantalla()
        except Exception:
            self.valor_actual = "Error"
            self._actualizar_pantalla()

    def _seleccionar_operador(self, operador):
        if self.valor_actual == "Error":
            return

        if self.primer_operando is not None and self.operador_pendiente and not self.reiniciar_pantalla:
            self._ejecutar_operacion()

        try:
            self.primer_operando = float(self.valor_actual)
            self.operador_pendiente = operador
            self.reiniciar_pantalla = True
            self.lbl_expresion.text = f"{self._formatear_numero(self.primer_operando)} {operador}"
            self._marcar_operador_activo(operador)
        except Exception:
            self.valor_actual = "Error"
            self._actualizar_pantalla()

    def _calcular_igual(self):
        if self.primer_operando is None or not self.operador_pendiente or self.valor_actual == "Error":
            return

        op1_txt = self._formatear_numero(self.primer_operando)
        op2_txt = self.valor_actual
        operador = self.operador_pendiente

        self._ejecutar_operacion()

        if self.valor_actual != "Error":
            expresion_completa = f"{op1_txt} {operador} {op2_txt}"
            self.lbl_expresion.text = expresion_completa
            self.bd.guardar_operacion(expresion_completa, self.valor_actual)

        self.primer_operando = None
        self.operador_pendiente = None
        self.reiniciar_pantalla = True
        self._marcar_operador_activo(None)

    def _ejecutar_operacion(self):
        try:
            segundo_operando = float(self.valor_actual)
            if self.operador_pendiente == "+":
                res = self.primer_operando + segundo_operando
            elif self.operador_pendiente == "-":
                res = self.primer_operando - segundo_operando
            elif self.operador_pendiente == "×":
                res = self.primer_operando * segundo_operando
            elif self.operador_pendiente == "÷":
                if segundo_operando == 0:
                    self.valor_actual = "Error"
                    self._actualizar_pantalla()
                    return
                res = self.primer_operando / segundo_operando

            self.valor_actual = self._formatear_numero(res)
            self._actualizar_pantalla()
        except Exception:
            self.valor_actual = "Error"
            self._actualizar_pantalla()

    def _formatear_numero(self, num):
        if abs(num) >= 1e12 or (0 < abs(num) < 1e-7):
            return f"{num:.5g}"
        if float(num).is_integer():
            return str(int(round(num)))
        return f"{num:.8f}".rstrip("0").rstrip(".")

    def _actualizar_pantalla(self):
        texto = self.valor_actual
        largo = len(texto)
        if largo <= 7:
            self.lbl_pantalla.font_size = "58sp"
        elif largo <= 10:
            self.lbl_pantalla.font_size = "44sp"
        elif largo <= 13:
            self.lbl_pantalla.font_size = "34sp"
        else:
            self.lbl_pantalla.font_size = "26sp"
        self.lbl_pantalla.text = texto

    def cargar_historial(self):
        self.lista_historial.clear_widgets()
        registros = self.bd.obtener_historial()

        if not registros:
            self.lista_historial.add_widget(
                TwoLineListItem(
                    text="Sin historial",
                    secondary_text="Las operaciones realizadas aparecerán aquí",
                    theme_text_color="Custom",
                    text_color=(1, 1, 1, 1),
                    secondary_theme_text_color="Custom",
                    secondary_text_color=(0.55, 0.55, 0.57, 1)
                )
            )
            return

        for _, operacion, resultado in registros:
            item = TwoLineListItem(
                text=resultado,
                secondary_text=operacion,
                theme_text_color="Custom",
                text_color=(1.0, 0.62, 0.04, 1),
                secondary_theme_text_color="Custom",
                secondary_text_color=(0.65, 0.65, 0.68, 1),
                on_release=lambda x, res=resultado: self.reutilizar_resultado(res)
            )
            self.lista_historial.add_widget(item)

    def reutilizar_resultado(self, resultado):
        self.valor_actual = resultado
        self.reiniciar_pantalla = True
        self._actualizar_pantalla()
        self.alternar_vista()

    def borrar_historial(self, instancia):
        self.bd.limpiar_historial()
        self.cargar_historial()

    def on_stop(self):
        self.bd.cerrar()


if __name__ == "__main__":
    CalculadoraIPhoneApp().run()
