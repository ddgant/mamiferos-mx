"""Sistema visual del panel: paleta, tipografías y plantilla de Plotly.

Paleta "noche de fototrampeo": la mayoría de los mamíferos de México son
nocturnos, así que la interfaz imita el cuadro de una cámara trampa de noche.
El ámbar ("brillo de ojos", eyeshine) es el único acento: marca la ciencia
ciudadana y el llamado a la acción. Todas las paletas de datos fueron validadas
(CVD, contraste, banda de luminosidad) contra la superficie #16282B.
"""
import plotly.graph_objects as go
import plotly.io as pio

NOCHE = "#0E1B1E"        # fondo de página
SOTOBOSQUE = "#16282B"   # superficie de tarjetas y gráficas
MUSGO = "#2A3F41"        # líneas, rejillas, bordes
LUNA = "#E8E4D8"         # texto principal / anillo de selección
NIEBLA = "#9AABA6"       # texto secundario
OJO = "#F2B33D"          # acento: brillo de ojos

FUENTE_DISPLAY = "Bricolage Grotesque, system-ui, sans-serif"
FUENTE_TEXTO = "Atkinson Hyperlegible, system-ui, sans-serif"
FUENTE_DATOS = "JetBrains Mono, ui-monospace, monospace"

# Categórica: origen del registro (orden fijo, validado en pares adyacentes)
ORIGEN_COLOR = {
    0: "#17A08C",  # Colección científica
    1: "#CC8A18",  # Ciencia ciudadana  (ámbar = "los ojos que miran")
    2: "#7B83DE",  # Observación de especialistas
    3: "#DB5F8E",  # Fototrampeo y sensores
    4: "#9AA33E",  # Literatura científica
}

# Ordinal de un solo tono (brasa): severidad NOM-059-SEMARNAT-2010
NOM_COLOR = {"": "#4E6264", "Pr": "#8C4A2A", "A": "#B8622F", "P": "#E08440", "E": "#F6B27A"}
NOM_ETIQUETA = {
    "": "Sin categoría", "Pr": "Sujeta a protección especial",
    "A": "Amenazada", "P": "En peligro de extinción", "E": "Probablemente extinta en vida silvestre",
}
IUCN_ORDEN = ["LC", "NT", "VU", "EN", "CR", "EX", "DD", "NE"]
IUCN_ETIQUETA = {
    "LC": "Preocupación menor", "NT": "Casi amenazada", "VU": "Vulnerable", "EN": "En peligro",
    "CR": "En peligro crítico", "EX": "Extinta", "DD": "Datos insuficientes", "NE": "No evaluada",
}

# Secuencial de un solo tono (verde agua): magnitud
SECUENCIAL = ["#1F4A48", "#2B6E66", "#3C9385", "#62B8A6", "#A3DDCF"]
ESCALA = [[i / (len(SECUENCIAL) - 1), c] for i, c in enumerate(SECUENCIAL)]


def _plantilla() -> go.layout.Template:
    t = go.layout.Template()
    t.layout = go.Layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FUENTE_TEXTO, color=LUNA, size=13),
        colorway=list(ORIGEN_COLOR.values()),
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor=NOCHE, bordercolor=MUSGO, font=dict(family=FUENTE_TEXTO, color=LUNA, size=13)),
        xaxis=dict(gridcolor=MUSGO, zeroline=False, linecolor=MUSGO, tickfont=dict(family=FUENTE_DATOS, size=11, color=NIEBLA)),
        yaxis=dict(gridcolor=MUSGO, zeroline=False, linecolor=MUSGO, tickfont=dict(family=FUENTE_DATOS, size=11, color=NIEBLA)),
        legend=dict(font=dict(color=NIEBLA, size=12), bgcolor="rgba(0,0,0,0)", orientation="h", y=-0.15),
    )
    return t


pio.templates["noche"] = _plantilla()
pio.templates.default = "noche"

GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}
