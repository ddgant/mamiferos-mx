"""Estructura de la página: arco narrativo en cinco capítulos + ficha de campo."""
from __future__ import annotations

from dash import dash_table, dcc, html

from .data import ANIO_MAX, ANIO_MIN, FILTROS_VACIOS, ORIGENES, cargar, resumen
from .theme import GRAPH_CONFIG

ESPECIE_INICIAL = "Phocoena sinus"  # la vaquita marina: endémica, en peligro crítico, ~10 individuos


def _grafica(id_: str, aria: str) -> html.Div:
    return html.Div(role="figure", **{"aria-label": aria}, children=dcc.Loading(
        dcc.Graph(id=id_, config=GRAPH_CONFIG, className="grafica"), type="dot", color="#F2B33D", delay_show=300))


def capitulo(num: int, eyebrow: str, titulo: str, intro, *cuerpo, id_texto: str, pista: str) -> html.Section:
    return html.Section(className="capitulo", id=f"cap-{num}", children=[
        html.P(f"Capítulo {num} · {eyebrow}", className="eyebrow"),
        html.H2(titulo),
        html.P(intro, className="intro"),
        html.P(id=id_texto, className="hallazgo", **{"aria-live": "polite"}),
        *cuerpo,
        html.P(pista, className="pista"),
    ])


def construir() -> html.Div:
    hechos, especies, _ = cargar()
    r = resumen(hechos)
    sp0 = int(especies.loc[especies["especie"] == ESPECIE_INICIAL, "sp_id"].iat[0])
    opciones = [{"label": f"{e} — {c}" if c else e, "value": int(i)}
                for i, e, c in especies[["sp_id", "especie", "nombre_comun"]].sort_values("especie").itertuples(index=False)]

    hero = html.Header(className="hero", children=html.Div(className="visor", children=[
        html.Span(className="esquina tl"), html.Span(className="esquina tr"),
        html.Span(className="esquina bl"), html.Span(className="esquina br"),
        html.Div(className="hud hud-top", children=[
            html.Span([html.Span("●", className="rec"), " REC  CAM-MX-01"]),
            html.Span("SNIB · CONABIO · CORTE 2026-03-01"),
        ]),
        html.Div(className="ojos", **{"aria-hidden": "true"}, children=[html.Span(className="ojo"), html.Span(className="ojo")]),
        html.H1(["Lo que no vemos", html.Br(), "al cerrar los ojos", html.Br(), "por México"]),
        html.P(className="lead", children=(
            "Casi todos nuestros mamíferos son pequeños, nocturnos y difíciles de ver. "
            f"Este panel reúne {r['registros']:,} registros de {r['especies']} especies nativas para contarte quiénes son, "
            "dónde viven, cuáles estamos perdiendo y quién los está mirando.")),
        html.Div(className="hud hud-bottom", children=[
            html.Span([html.B(f"{r['especies']}"), " especies nativas"]),
            html.Span([html.B(f"{r['endemicas']}"), " sólo viven aquí"]),
            html.Span([html.B(f"{r['en_nom']}"), " protegidas por la NOM-059"]),
            html.A("Empieza a explorar ↓", href="#cap-1", className="bajar"),
        ]),
    ]))

    contexto = html.Nav(className="contexto", **{"aria-label": "Filtros activos"}, children=[
        html.Span("Estás viendo:", className="contexto-label"),
        html.Div(id="chips", className="chips"),
        dcc.Checklist(id="sw-endemicas", options=[{"label": " Sólo endémicas", "value": "si"}], value=[], className="switch"),
        html.Button("Ver todo México", id="btn-reset", className="btn-reset", n_clicks=0),
    ])

    kpis = html.Div(id="kpis", className="kpis", **{"aria-live": "polite"})

    cap1 = capitulo(1, "¿Quiénes son?", "Una nación de roedores y murciélagos",
                    "Cada anillo es un nivel del árbol de la vida: orden, familia y género. El tamaño es el número de "
                    "especies; el color, qué tanto de ese grupo existe sólo en México.",
                    _grafica("g-taxonomia", "Gráfica solar de la taxonomía de mamíferos"),
                    id_texto="txt-taxonomia",
                    pista="Toca un grupo para filtrar todo el panel y bajar un nivel. Toca el centro para subir.")

    cap2 = capitulo(2, "¿Dónde viven?", "El sur tiene más especies; el centro, las que no existen en ningún otro lugar",
                    "Cada hexágono es un estado, acomodado según su posición aproximada. Cambia la pregunta para ver "
                    "cómo se mueve el mapa.",
                    dcc.RadioItems(id="rb-metrica", className="segmentos", value="especies", inline=True, options=[
                        {"label": "Especies", "value": "especies"}, {"label": "Endémicas", "value": "endemicas"},
                        {"label": "En riesgo (NOM-059)", "value": "riesgo"}, {"label": "Registros", "value": "registros"}]),
                    _grafica("g-mapa", "Mapa hexagonal de México por estado"),
                    id_texto="txt-mapa",
                    pista="Toca un estado para ver sólo sus especies; tócalo otra vez para soltarlo.")

    cap3 = capitulo(3, "¿Cuáles están en riesgo?", "México y el mundo no siempre ven el mismo peligro",
                    "Filas: la Norma Oficial Mexicana NOM-059. Columnas: la Lista Roja global de la UICN. "
                    "Cada número es una cantidad de especies.",
                    _grafica("g-riesgo", "Matriz de riesgo NOM-059 contra UICN"),
                    html.P(className="leyenda-codigos", children=(
                        "LC preocupación menor · NT casi amenazada · VU vulnerable · EN en peligro · CR en peligro crítico · "
                        "EX extinta · DD datos insuficientes · NE no evaluada")),
                    id_texto="txt-riesgo",
                    pista="Toca una celda para quedarte con esas especies en todo el panel.")

    cap4 = capitulo(4, "Los que casi nadie ha visto", "Hay especies que llevan décadas sin aparecer en los datos",
                    "Cada punto es una especie: qué tan seguido la hemos registrado y cuándo fue la última vez. "
                    "Las de color brasa están protegidas por la ley.",
                    _grafica("g-olvidadas", "Dispersión de especies por último registro y número de registros"),
                    html.Div(className="buscador", children=[
                        html.Label("Busca una especie", htmlFor="dd-especie"),
                        dcc.Dropdown(id="dd-especie", options=opciones, value=sp0, clearable=False,
                                     placeholder="Escribe un nombre científico o común…"),
                    ]),
                    id_texto="txt-olvidadas",
                    pista="Toca un punto para abrir su ficha de campo.")

    cap5 = capitulo(5, "¿Quién los está mirando?", "Hoy los ojos que más registran son los de la gente",
                    "Durante un siglo, conocer a un mamífero significaba atraparlo y guardarlo en un museo. "
                    "Mira cómo cambió eso.",
                    dcc.RadioItems(id="rb-modo", className="segmentos", value="abs", inline=True, options=[
                        {"label": "Registros por año", "value": "abs"}, {"label": "Proporción", "value": "pct"}]),
                    _grafica("g-origen", "Área apilada de registros por año según su origen"),
                    html.Div(className="origen-wrap", children=[
                        html.Label("Quedarme sólo con", htmlFor="rb-origen"),
                        dcc.RadioItems(id="rb-origen", className="segmentos origenes", value="todos", inline=True,
                                       options=[{"label": "Todos", "value": "todos"}] + [
                                           {"label": html.Span([html.I(className=f"punto o{k}"), v]), "value": str(k)}
                                           for k, v in ORIGENES.items()]),
                    ]),
                    html.Div(className="slider-wrap", children=[
                        html.Label("Periodo", htmlFor="sl-anios"),
                        dcc.RangeSlider(id="sl-anios", min=ANIO_MIN, max=ANIO_MAX, step=1, value=[ANIO_MIN, ANIO_MAX],
                                        marks={a: str(a) for a in range(ANIO_MIN, ANIO_MAX + 1, 25)},
                                        tooltip={"placement": "bottom", "always_visible": False}, allowCross=False),
                    ]),
                    id_texto="txt-origen",
                    pista="Elige un origen para filtrar todo el panel. Mueve el periodo para recortar los demás capítulos.")

    cierre = html.Section(className="cierre", id="cierre", children=[
        html.P("Epílogo", className="eyebrow"),
        html.H2(["Tu foto también es un dato."]),
        html.P(id="txt-cierre", className="intro"),
        html.A("Sube tu primera observación a NaturaLista →", href="https://www.naturalista.mx", target="_blank",
               rel="noopener", className="cta"),
    ])

    datos = html.Details(className="datos", children=[
        html.Summary("Ver la tabla de especies de tu selección"),
        dash_table.DataTable(
            id="tabla", page_size=12, sort_action="native", filter_action="native", export_format="csv",
            columns=[{"name": n, "id": i} for i, n in [
                ("especie", "Especie"), ("nombre_comun", "Nombre común"), ("orden", "Orden"), ("familia", "Familia"),
                ("endemica_txt", "Endémica"), ("nom059", "NOM-059"), ("iucn", "UICN"), ("registros", "Registros"),
                ("ultimo", "Último año"), ("estados", "Estados")]],
            style_as_list_view=True, style_table={"overflowX": "auto"},
            style_header={"backgroundColor": "#0E1B1E", "color": "#9AABA6", "fontWeight": "700", "border": "none"},
            style_cell={"backgroundColor": "#16282B", "color": "#E8E4D8", "border": "1px solid #2A3F41",
                        "fontFamily": "Atkinson Hyperlegible, sans-serif", "fontSize": 13, "textAlign": "left", "padding": "6px 10px"},
            style_filter={"backgroundColor": "#0E1B1E", "color": "#E8E4D8"},
        ),
    ])

    ficha = html.Aside(className="ficha", **{"aria-label": "Ficha de campo de la especie seleccionada"}, children=[
        html.P("Ficha de campo", className="eyebrow"),
        html.Div(id="ficha-contenido"),
    ])

    pie = html.Footer(className="pie", children=[
        html.P(["Datos: CONABIO (2026). Ejemplares de mamíferos del Sistema Nacional de Información sobre Biodiversidad "
                "(SNIB), corte 2026-03-01. ", html.A("snib.mx", href="http://www.snib.mx", target="_blank"),
                ". Se excluyen fósiles, especies exóticas y registros fuera de México. "
                "Panel con fines educativos; las categorías de riesgo provienen del propio SNIB."]),
    ])

    return html.Div(className="app", children=[
        dcc.Store(id="filtros", data=FILTROS_VACIOS),
        hero, contexto,
        html.Div(className="rejilla", children=[
            html.Main(className="principal", children=[kpis, cap1, cap2, cap3, cap4, cap5, cierre, datos]),
            ficha,
        ]),
        pie,
    ])
