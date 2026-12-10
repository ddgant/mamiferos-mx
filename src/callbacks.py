"""Lógica de interacción.

Flujo de datos (una sola fuente de verdad):

    clic en gráfica / control  ──►  actualizar_filtros  ──►  dcc.Store("filtros")
                                                               │
                         ┌─────────────────────────────────────┼──────────────────────┐
                         ▼                                     ▼                      ▼
                 render_panel (4 gráficas,          render_olvidadas         render_ficha
                 KPIs, textos, chips, tabla)        (dispersión + especie)   (ficha de campo)
"""
from __future__ import annotations

import copy

import pandas as pd
from dash import ALL, Input, Output, State, ctx, dcc, html, no_update

from . import figures as fg
from .data import (ANIO_MAX, ANIO_MIN, FILTROS_VACIOS, NIVELES, ORIGENES, PAISAJES, aplicar_filtros,
                   cargar, describir_filtros, es_rango_completo, resumen)
from .theme import GRAPH_CONFIG, IUCN_ETIQUETA, NOM_ETIQUETA



def _taxon_desde_id(id_: str | None):
    if not id_:
        return None
    partes = id_.split("/")
    return {"nivel": NIVELES[len(partes) - 1], "valor": partes[-1]}


def _id_taxon(hechos: pd.DataFrame, taxon) -> str | None:
    if not taxon:
        return None
    fila = hechos[hechos[taxon["nivel"]] == taxon["valor"]].iloc[0]
    return "/".join(str(fila[n]) for n in NIVELES[: NIVELES.index(taxon["nivel"]) + 1])


def nuevo_estado_filtros(f: dict, disparador, datos: dict, hechos: pd.DataFrame) -> dict:
    """Función pura (testeable) que traduce un evento de interfaz en el nuevo estado de filtros."""
    f = copy.deepcopy({**FILTROS_VACIOS, **(f or {})})
    if disparador == "btn-reset":
        return copy.deepcopy(FILTROS_VACIOS)
    if isinstance(disparador, dict) and disparador.get("type") == "chip":
        clave = disparador["key"]
        f[clave] = copy.deepcopy(FILTROS_VACIOS[clave])
        return f
    punto = (datos.get("click") or {}).get("points", [{}])[0] if datos.get("click") else {}
    if disparador == "g-taxonomia" and punto:
        clic = punto.get("id")
        actual = _id_taxon(hechos, f["taxon"])
        if clic == actual:  # clic en el centro de la vista actual = subir un nivel
            padre = clic.rsplit("/", 1)[0] if "/" in clic else None
            f["taxon"] = _taxon_desde_id(padre)
        else:
            f["taxon"] = _taxon_desde_id(clic)
    elif disparador == "g-mapa" and punto and "customdata" in punto:
        est = int(punto["customdata"][0])
        f["estado"] = None if f["estado"] == est else est
    elif disparador == "g-riesgo" and punto:
        nom = {v: k for k, v in fg.NOM_CORTA.items()}[punto["y"]]
        nuevo = {"nom": nom, "iucn": punto["x"]}
        f["riesgo"] = None if f["riesgo"] == nuevo else nuevo
    elif disparador == "rb-origen":
        v = datos.get("origen")
        f["origen"] = None if v in (None, "todos") else int(v)
    elif disparador == "sl-anios":
        f["anios"] = [int(v) for v in datos["anios"]]
    elif disparador == "sw-endemicas":
        f["endemicas"] = "si" in (datos.get("endemicas") or [])
    return f


def registrar(app) -> None:
    hechos, especies, estados = cargar()
    nombre_estado = estados.set_index("estado_id")["estado"]

    @app.callback(
        Output("filtros", "data"), Output("sl-anios", "value"), Output("sw-endemicas", "value"), Output("rb-origen", "value"),
        Input("g-taxonomia", "clickData"), Input("g-mapa", "clickData"), Input("g-riesgo", "clickData"),
        Input("rb-origen", "value"), Input("sl-anios", "value"), Input("sw-endemicas", "value"),
        Input("btn-reset", "n_clicks"), Input({"type": "chip", "key": ALL}, "n_clicks"),
        State("filtros", "data"), prevent_initial_call=True,
    )
    def actualizar_filtros(c_tax, c_mapa, c_riesgo, origen, anios, endem, _reset, chips, f):
        disp = ctx.triggered_id
        if isinstance(disp, dict) and not any(chips or []):
            return no_update, no_update, no_update, no_update  # chips recién creadas disparan con n_clicks=0
        clicks = {"g-taxonomia": c_tax, "g-mapa": c_mapa, "g-riesgo": c_riesgo}
        nuevo = nuevo_estado_filtros(f, disp, {"click": clicks.get(disp) if isinstance(disp, str) else None,
                                               "anios": anios, "endemicas": endem, "origen": origen}, hechos)
        return (nuevo, nuevo["anios"], (["si"] if nuevo["endemicas"] else []),
                "todos" if nuevo["origen"] is None else str(nuevo["origen"]))

    @app.callback(
        Output("g-taxonomia", "figure"), Output("g-mapa", "figure"), Output("g-riesgo", "figure"),
        Output("g-origen", "figure"), Output("kpis", "children"), Output("chips", "children"),
        Output("txt-taxonomia", "children"), Output("txt-mapa", "children"), Output("txt-riesgo", "children"),
        Output("txt-origen", "children"), Output("txt-cierre", "children"), Output("tabla", "data"),
        Input("filtros", "data"), Input("rb-metrica", "value"), Input("rb-modo", "value"),
    )
    def render_panel(f, metrica, modo):
        f = {**FILTROS_VACIOS, **(f or {})}
        todo = aplicar_filtros(hechos, f)
        r = resumen(todo)

        # ---- KPIs
        kpis = [
            _kpi(f"{r['especies']:,}", "especies"),
            _kpi(f"{r['pct_endemicas']:.0f}%", f"endémicas ({r['endemicas']})"),
            _kpi(f"{r['en_nom']:,}", "en la NOM-059"),
            _kpi(f"{r['registros']:,}", "registros"),
        ]
        chips = [html.Button([t, html.Span(" ×", **{"aria-hidden": "true"})], id={"type": "chip", "key": k},
                             className="chip", title="Quitar filtro", n_clicks=0)
                 for k, t in describir_filtros(f, especies, estados)] or [html.Span("Todo México, todas las especies", className="chip-vacio")]

        # ---- 1. Taxonomía
        d_tax = aplicar_filtros(hechos, f, excluir={"taxon"})
        fig_tax = fg.sunburst_taxonomia(d_tax, f)
        txt_tax = _texto_taxonomia(todo)

        # ---- 2. Mapa
        d_map = aplicar_filtros(hechos, f, excluir={"estado"})
        fig_map = fg.mapa_hex(d_map, estados, metrica, f["estado"])
        txt_map = _texto_mapa(d_map, todo, f, metrica, nombre_estado)

        # ---- 3. Riesgo
        d_rie = aplicar_filtros(hechos, f, excluir={"riesgo"})
        fig_rie = fg.matriz_riesgo(d_rie, f["riesgo"])
        txt_rie = _texto_riesgo(d_rie)

        # ---- 5. Origen
        d_ori = aplicar_filtros(hechos, f, excluir={"anios", "origen"})
        fig_ori = fg.flujo_origen(d_ori, f, modo)
        txt_ori, txt_cierre = _texto_origen(d_ori)

        tabla = fg.tabla_especies(todo, especies)
        tabla["endemica_txt"] = tabla["endemica"].map({True: "Sí", False: "No"})
        tabla["nom059"] = tabla["nom059"].replace("", "—")
        tabla["ultimo"] = tabla["ultimo"].fillna(0).astype(int).replace(0, None)
        cols = ["especie", "nombre_comun", "orden", "familia", "endemica_txt", "nom059", "iucn", "registros", "ultimo", "estados"]
        return (fig_tax, fig_map, fig_rie, fig_ori, kpis, chips, txt_tax, txt_map, txt_rie, txt_ori, txt_cierre,
                tabla.sort_values("registros", ascending=False)[cols].to_dict("records"))

    @app.callback(Output("dd-especie", "value"),
                  Input("g-olvidadas", "clickData"), Input("tabla", "active_cell"), State("tabla", "derived_viewport_data"),
                  prevent_initial_call=True)
    def elegir_especie(click, celda, vista):
        if ctx.triggered_id == "g-olvidadas" and click:
            cd = click["points"][0].get("customdata")
            return int(cd[0]) if cd else no_update
        if ctx.triggered_id == "tabla" and celda and vista:
            nombre = vista[celda["row"]]["especie"]
            return int(especies.loc[especies["especie"] == nombre, "sp_id"].iat[0])
        return no_update

    @app.callback(Output("g-olvidadas", "figure"), Output("txt-olvidadas", "children"),
                  Input("filtros", "data"), Input("dd-especie", "value"))
    def render_olvidadas(f, sp):
        d = aplicar_filtros(hechos, f, excluir={"anios"})  # "último registro" sólo tiene sentido con toda la historia
        t = fg.tabla_especies(d, especies)
        silencio = t[(t["ultimo"] < fg.SILENCIO_ANIO) & (t["registros"] < fg.SILENCIO_MAX_REGISTROS)]
        prot = int((silencio["nom059"] != "").sum())
        sin_fecha = int(t["ultimo"].isna().sum())
        if t.empty:
            txt = "No hay especies con esta combinación de filtros."
        else:
            txt = (f"{len(silencio)} de {len(t)} especies están en la zona de silencio: casi nadie las ha registrado y nadie "
                   f"lo ha hecho en este siglo. {prot} de ellas están protegidas por la NOM-059. ¿Siguen ahí o ya las perdimos?")
            if sin_fecha:
                txt += f" ({sin_fecha} especies sin año de colecta no aparecen en la gráfica.)"
        return fg.dispersion_olvidadas(t, sp), txt

    @app.callback(Output("ficha-contenido", "children"), Input("dd-especie", "value"))
    def render_ficha(sp):
        if sp is None:
            return html.P("Toca un punto del capítulo 4 o busca una especie.", className="pista")
        e = especies.set_index("sp_id").loc[int(sp)]
        d = hechos[hechos["sp_id"] == int(sp)]
        n = int(d["n"].sum())
        con_anio = d[d["anio"] > 0]
        top_est = d.groupby("estado_id")["n"].sum().nlargest(5)
        paisaje = d.groupby("paisaje")["n"].sum()
        pct_transf = 100 * paisaje.get(2, 0) / max(paisaje.drop(3, errors="ignore").sum(), 1)
        insignias = []
        if e["endemica"]:
            insignias.append(html.Span("Endémica de México", className="insignia endemica"))
        if e["nom059"]:
            insignias.append(html.Span(f"NOM-059 · {NOM_ETIQUETA[e['nom059']]}", className=f"insignia nom nom-{e['nom059']}"))
        insignias.append(html.Span(f"UICN · {IUCN_ETIQUETA[e['iucn']]}", className="insignia"))
        if e["cites"]:
            insignias.append(html.Span(f"CITES Apéndice {e['cites']}", className="insignia"))
        return [
            html.H3(e["nombre_comun"][:1].upper() + e["nombre_comun"][1:] if e["nombre_comun"] else "Sin nombre común registrado",
                    className="ficha-nombre"),
            html.P(html.I(e["especie"]), className="ficha-cientifico"),
            html.P(f"{e['orden']} › {e['familia']} › {e['genero']}", className="ficha-taxo"),
            html.P(["En lenguas originarias: ", html.Span(e["nombres_originarios"])], className="ficha-originarios")
            if e["nombres_originarios"] else None,
            html.Div(insignias, className="insignias"),
            html.Dl(className="ficha-datos", children=[
                html.Dt("Registros"), html.Dd(f"{n:,}"),
                html.Dt("Primer / último año"),
                html.Dd(f"{int(con_anio['anio'].min())} / {int(con_anio['anio'].max())}" if not con_anio.empty else "sin fecha"),
                html.Dt("Estados con registro"), html.Dd(str(d.loc[d['estado_id'] != 33, 'estado_id'].nunique())),
                html.Dt("En paisaje transformado"), html.Dd(f"{pct_transf:.0f}%"),
            ]),
            html.P("Registros por década", className="ficha-sub"),
            dcc.Graph(figure=fg.mini_decadas(d), config=GRAPH_CONFIG, className="mini"),
            html.P("¿Quién la registró?", className="ficha-sub"),
            dcc.Graph(figure=fg.barra_origen(d), config=GRAPH_CONFIG, className="mini"),
            html.P(" · ".join(f"{ORIGENES[o]} {100 * v / n:.0f}%" for o, v in d.groupby('origen')['n'].sum().items()),
                   className="ficha-leyenda"),
            html.P("Dónde se ha visto más", className="ficha-sub"),
            html.Ol([html.Li(f"{nombre_estado[i]} · {v:,}") for i, v in top_est.items()], className="ficha-estados"),
            html.A("Ver fotos en NaturaLista →", href=f"https://www.naturalista.mx/taxa/search?q={e['especie'].replace(' ', '+')}",
                   target="_blank", rel="noopener", className="ficha-link"),
        ]


# ---------------------------------------------------------------- textos narrativos dinámicos
def _kpi(valor: str, etiqueta: str) -> html.Div:
    return html.Div(className="kpi", children=[html.Span(valor, className="kpi-valor"), html.Span(etiqueta, className="kpi-etiqueta")])


def _texto_taxonomia(d: pd.DataFrame) -> str:
    sp = d.drop_duplicates("sp_id")
    if sp.empty:
        return "Sin especies en esta selección."
    por_orden = sp["orden"].astype(str).value_counts()
    if len(por_orden) == 1:
        fam = sp["familia"].astype(str).value_counts()
        return (f"En tu selección hay {len(sp)} especies de {len(fam)} familia(s); "
                f"{fam.index[0]} es la más diversa con {fam.iat[0]}. {sp['endemica'].mean() * 100:.0f}% sólo existen en México.")
    top2 = por_orden.iloc[:2]
    pct = 100 * top2.sum() / len(sp)
    txt = f"{top2.index[0]} y {top2.index[1]} suman {pct:.0f}% de las {len(sp)} especies."
    if set(top2.index) == {"Rodentia", "Chiroptera"}:
        txt += " Los grandes y carismáticos —jaguares, venados, monos— son la minoría."
    return txt


def _texto_mapa(d_map, todo, f, metrica, nombre_estado) -> str:
    etiquetas = {"especies": "especies", "endemicas": "especies endémicas", "riesgo": "especies en riesgo", "registros": "registros"}
    v = fg.metrica_por_estado(d_map, metrica).drop(33, errors="ignore")
    if v.empty:
        return "Sin datos para esta selección."
    if f["estado"] is not None:
        r = resumen(todo)
        return (f"En {nombre_estado[int(f['estado'])]} hay {r['especies']} especies registradas en tu selección; "
                f"{r['endemicas']} sólo existen en México y {r['en_nom']} están en la NOM-059.")
    top = v.nlargest(3)
    return (f"{nombre_estado[top.index[0]]}, {nombre_estado[top.index[1]]} y {nombre_estado[top.index[2]]} encabezan en "
            f"{etiquetas[metrica]} ({top.iat[0]:,}, {top.iat[1]:,} y {top.iat[2]:,}). "
            "Ojo: más registros también significa más gente buscando.")


def _texto_riesgo(d: pd.DataFrame) -> str:
    sp = d.drop_duplicates("sp_id")
    nom = sp[sp["nom059"] != ""]
    if nom.empty:
        return "Ninguna especie de tu selección está en la NOM-059."
    lc = int((nom["iucn"] == "LC").sum())
    return (f"{len(nom)} especies están protegidas por la ley mexicana, pero {lc} de ellas ({100 * lc / len(nom):.0f}%) son "
            "de «preocupación menor» para la UICN. Una especie puede estar bien en el continente y mal en México.")


def _texto_origen(d: pd.DataFrame) -> tuple[str, str]:
    reciente = d[d["anio"] >= 2014]
    if reciente.empty:
        return "No hay registros desde 2014 en esta selección.", "Cada observación cuenta."
    pct = 100 * reciente.loc[reciente["origen"] == 1, "n"].sum() / reciente["n"].sum()
    antes = d[(d["anio"] > 0) & (d["anio"] < 2014)]
    pct_antes = 100 * antes.loc[antes["origen"] == 1, "n"].sum() / max(antes["n"].sum(), 1)
    txt = f"Desde 2014, {pct:.0f}% de los registros de tu selección vienen de ciencia ciudadana; antes eran el {pct_antes:.0f}%. "
    txt += ("Gente con un celular está llenando huecos que los museos no alcanzaron." if pct >= 30 else
            "En este grupo todavía dependemos de especialistas: son especies difíciles de fotografiar.")
    cierre = (f"Las especies de la zona de silencio no necesitan otro museo: necesitan más ojos. "
              f"Hoy {pct:.0f} de cada 100 registros nuevos los sube alguien como tú.")
    return txt, cierre
