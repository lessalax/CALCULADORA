from kivy.config import Config

# Tamaño fijo de celular (no se puede agrandar ni hacer pequeño)
Config.set("graphics", "width", "360")
Config.set("graphics", "height", "680")
Config.set("graphics", "resizable", False)

import sqlite3
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDIconButton
from kivymd.uix.list import MDList, TwoLineListItem
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.core.window import Window

Window.clearcolor = (0.055, 0.055, 0.065, 1)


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


class CalculadoraApp(MDApp):

    def build(self):
        self.title = "Calculadora"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Blue"

        ruta_bd = self.user_data_dir + "/historial_calc.db"
        self.bd = BaseDatosCalculadora(ruta_bd)

        self.expresion = ""
        self.mostrando_historial = False

        # Contenedor principal
        self.principal = MDBoxLayout(
            orientation="vertical",
            md_bg_color=(0.055, 0.055, 0.065, 1),
            padding=[dp(16), dp(10), dp(16), dp(16)],
            spacing=dp(8)
        )

        # Cabecera fija superior
        cabecera = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40),
            padding=[dp(4), 0, dp(0), 0]
        )

        self.lbl_titulo_app = MDLabel(
            text="CALCULADORA",
            font_style="Caption",
            theme_text_color="Custom",
            text_color=(0.55, 0.57, 0.63, 1),
            bold=True,
            valign="center"
        )

        self.btn_historial = MDIconButton(
            icon="history",
            icon_size="22sp",
            theme_text_color="Custom",
            text_color=(0.78, 0.82, 0.90, 1),
            pos_hint={"center_y": 0.5},
            on_release=lambda x: self.alternar_vista()
        )

        cabecera.add_widget(self.lbl_titulo_app)
        cabecera.add_widget(self.btn_historial)
        self.principal.add_widget(cabecera)

        # Vistas
        self.vista_calc = self.crear_vista_calculadora()
        self.vista_hist = self.crear_vista_historial()

        self.principal.add_widget(self.vista_calc)
        return self.principal

    def crear_vista_calculadora(self):
        layout = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12)
        )

        # Visor con proporción exacta para que nada se corte
        visor = MDBoxLayout(
            orientation="vertical",
            size_hint_y=0.28,
            padding=[dp(8), dp(6), dp(8), dp(6)],
            spacing=dp(4)
        )

        self.lbl_operacion = MDLabel(
            text="",
            halign="right",
            valign="bottom",
            theme_text_color="Custom",
            text_color=(0.52, 0.55, 0.62, 1),
            font_size="18sp",
            size_hint_y=0.35
        )

        self.lbl_resultado = MDLabel(
            text="0",
            halign="right",
            valign="center",
            theme_text_color="Custom",
            text_color=(0.97, 0.97, 0.99, 1),
            font_size="44sp",
            bold=True,
            size_hint_y=0.65
        )

        visor.add_widget(self.lbl_operacion)
        visor.add_widget(self.lbl_resultado)
        layout.add_widget(visor)

        # Teclado completo visible y bien distribuido
        teclado = MDGridLayout(
            cols=4,
            spacing=dp(10),
            size_hint_y=0.72
        )

        botones = [
            ("AC", "funcion"), ("⌫", "funcion"), ("%", "funcion"), ("÷", "operador"),
            ("7", "numero"),   ("8", "numero"),  ("9", "numero"),  ("×", "operador"),
            ("4", "numero"),   ("5", "numero"),  ("6", "numero"),  ("-", "operador"),
            ("1", "numero"),   ("2", "numero"),  ("3", "numero"),  ("+", "operador"),
            ("00", "numero"),  ("0", "numero"),  (".", "numero"),  ("=", "igual")
        ]

        for texto, tipo in botones:
            if tipo == "numero":
                color_fondo = (0.125, 0.125, 0.145, 1)
                color_texto = (0.95, 0.95, 0.97, 1)
            elif tipo == "funcion":
                color_fondo = (0.21, 0.215, 0.245, 1)
                color_texto = (0.85, 0.87, 0.92, 1)
            elif tipo == "operador":
                color_fondo = (0.14, 0.22, 0.38, 1)
                color_texto = (0.38, 0.68, 1.0, 1)
            else:
                color_fondo = (0.16, 0.47, 1.0, 1)
                color_texto = (1, 1, 1, 1)

            btn = MDRaisedButton(
                text=texto,
                font_size="21sp",
                size_hint=(1, 1),
                rounded_button=True,
                md_bg_color=color_fondo,
                theme_text_color="Custom",
                text_color=color_texto,
                elevation=0,
                on_release=self.al_presionar_boton
            )
            teclado.add_widget(btn)

        layout.add_widget(teclado)
        return layout

    def crear_vista_historial(self):
        layout = MDBoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(4), dp(4), dp(4), 0]
        )

        encabezado = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(44)
        )

        titulo = MDLabel(
            text="Historial reciente",
            font_size="18sp",
            bold=True,
            valign="center",
            theme_text_color="Custom",
            text_color=(0.95, 0.95, 0.97, 1)
        )

        btn_borrar_hist = MDIconButton(
            icon="delete-sweep-outline",
            icon_size="22sp",
            theme_text_color="Custom",
            text_color=(0.95, 0.38, 0.42, 1),
            pos_hint={"center_y": 0.5},
            on_release=self.borrar_todo_historial
        )

        encabezado.add_widget(titulo)
        encabezado.add_widget(btn_borrar_hist)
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
            self.lbl_titulo_app.text = "HISTORIAL"
            self.btn_historial.icon = "calculator-variant-outline"
            self.mostrando_historial = True
        else:
            self.principal.remove_widget(self.vista_hist)
            self.principal.add_widget(self.vista_calc)
            self.lbl_titulo_app.text = "CALCULADORA"
            self.btn_historial.icon = "history"
            self.mostrando_historial = False

    def al_presionar_boton(self, instancia):
        valor = instancia.text

        if valor == "AC":
            self.expresion = ""
            self.lbl_operacion.text = ""
            self.lbl_resultado.text = "0"
            self.lbl_resultado.font_size = "44sp"

        elif valor == "⌫":
            self.expresion = self.expresion[:-1]
            self.lbl_resultado.text = self.expresion if self.expresion else "0"
            self.ajustar_tamano_texto()

        elif valor == "=":
            self.calcular_resultado()

        else:
            if self.lbl_resultado.text == "Error":
                self.expresion = ""

            if valor in ["+", "-", "×", "÷", "%", "."]:
                if not self.expresion and valor != "-":
                    return
                if self.expresion and self.expresion[-1] in ["+", "-", "×", "÷", "%", "."]:
                    self.expresion = self.expresion[:-1]

            self.expresion += valor
            self.lbl_resultado.text = self.expresion
            self.ajustar_tamano_texto()

    def ajustar_tamano_texto(self):
        largo = len(self.lbl_resultado.text)
        if largo <= 9:
            self.lbl_resultado.font_size = "44sp"
        elif largo <= 13:
            self.lbl_resultado.font_size = "32sp"
        else:
            self.lbl_resultado.font_size = "24sp"

    def calcular_resultado(self):
        if not self.expresion:
            return

        try:
            formula = (
                self.expresion
                .replace("×", "*")
                .replace("÷", "/")
                .replace("%", "/100")
            )

            resultado_num = eval(formula)

            if isinstance(resultado_num, float) and resultado_num.is_integer():
                resultado_str = str(int(resultado_num))
            else:
                resultado_str = str(round(resultado_num, 6))

            self.bd.guardar_operacion(self.expresion, resultado_str)

            self.lbl_operacion.text = f"{self.expresion} ="
            self.lbl_resultado.text = resultado_str
            self.ajustar_tamano_texto()
            self.expresion = resultado_str

        except Exception:
            self.lbl_operacion.text = self.expresion
            self.lbl_resultado.text = "Error"
            self.expresion = ""

    def cargar_historial(self):
        self.lista_historial.clear_widgets()
        registros = self.bd.obtener_historial()

        if not registros:
            self.lista_historial.add_widget(
                TwoLineListItem(
                    text="Sin operaciones aún",
                    secondary_text="Tus cálculos aparecerán aquí automáticamente",
                    theme_text_color="Custom",
                    text_color=(0.85, 0.85, 0.90, 1),
                    secondary_theme_text_color="Custom",
                    secondary_text_color=(0.50, 0.52, 0.58, 1)
                )
            )
            return

        for _, operacion, resultado in registros:
            item = TwoLineListItem(
                text=f"= {resultado}",
                secondary_text=operacion,
                theme_text_color="Custom",
                text_color=(0.38, 0.68, 1.0, 1),
                secondary_theme_text_color="Custom",
                secondary_text_color=(0.65, 0.67, 0.73, 1),
                on_release=lambda x, res=resultado: self.reutilizar_resultado(res)
            )
            self.lista_historial.add_widget(item)

    def reutilizar_resultado(self, resultado):
        self.expresion = resultado
        self.lbl_operacion.text = "Desde historial"
        self.lbl_resultado.text = resultado
        self.ajustar_tamano_texto()
        self.alternar_vista()

    def borrar_todo_historial(self, instancia):
        self.bd.limpiar_historial()
        self.cargar_historial()

    def on_stop(self):
        self.bd.cerrar()


CalculadoraApp().run()