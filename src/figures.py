"""Constructores de figuras. Cada función recibe datos ya filtrados y el estado
de filtros (para dibujar la selección actual) y devuelve un go.Figure."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .data import ANIO_MAX, ANIO_MIN, ORIGENES, es_rango_completo
from .theme import (ESCALA, FUENTE_DATOS, FUENTE_DISPLAY, FUENTE_TEXTO, IUCN_ETIQUETA, IUCN_ORDEN, LUNA, MUSGO,
                    NIEBLA, NOCHE, NOM_COLOR, NOM_ETIQUETA, OJO, ORIGEN_COLOR, SECUENCIAL, SOTOBOSQUE)


def vacia(msg: str = "No hay registros con esta combinación de filtros.\nQuita un filtro para ver datos.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg.replace("\n", "<br>"), showarrow=False, font=dict(color=NIEBLA, size=14),
                       x=0.5, y=0.5, xref="paper", yref="paper")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


# ---------------------------------------------------------------- 1. Taxonomía
def sunburst_taxonomia(df: pd.DataFrame, filtros: dict) -> go.Figure:
    sp = df.drop_duplicates("sp_id")[["sp_id", "orden", "familia", "genero", "endemica"]].astype({"orden": str, "familia": str, "genero": str})
    if sp.empty:
        return vacia()
    filas = []
    for nivel, claves in (("orden", ["orden"]), ("familia", ["orden", "familia"]), ("genero", ["orden", "familia", "genero"])):
        g = sp.groupby(claves).agg(n=("sp_id", "size"), end=("endemica", "sum")).reset_index()
        for _, r in g.iterrows():
            ruta = [r[c] for c in claves]
            filas.append({
                "id": "/".join(ruta), "padre": "/".join(ruta[:-1]), "etiqueta": ruta[-1],
                "nivel": nivel, "n": int(r.n), "end": int(r.end), "pct": 100 * r.end / r.n,
            })
    t = pd.DataFrame(filas)
    nivel_raiz = ""
    if filtros.get("taxon"):
        sel = t[(t.nivel == filtros["taxon"]["nivel"]) & (t.etiqueta == filtros["taxon"]["valor"])]
        if not sel.empty:
            nivel_raiz = sel.id.iat[0]
    fig = go.Figure(go.Sunburst(
        ids=t.id, labels=t.etiqueta, parents=t.padre, values=t.n, branchvalues="total",
        level=nivel_raiz, maxdepth=2,
        customdata=np.stack([t.nivel, t.n, t.end, t.pct.round(0)], axis=-1),
        marker=dict(colors=t.pct, colorscale=ESCALA, cmin=0, cmax=80, line=dict(color=SOTOBOSQUE, width=2),
                    colorbar=dict(title=dict(text="% endémicas", font=dict(size=11, color=NIEBLA)), thickness=8, len=0.6,
                                  tickfont=dict(family=FUENTE_DATOS, size=10, color=NIEBLA), ticksuffix="%", outlinewidth=0, x=1.02)),
        hovertemplate="<b>%{label}</b> · %{customdata[0]}<br>%{customdata[1]} especies<br>%{customdata[2]} endémicas (%{customdata[3]}%)<extra></extra>",
        insidetextorientation="radial", textfont=dict(family=FUENTE_TEXTO, size=12),
        sort=True,
    ))
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=470, uniformtext=dict(minsize=10, mode="hide"))
    return fig



# ---------------------------------------------------------------- 2. Mapa hexagonal
def _hexagono(cx: float, cy: float, r: float) -> tuple[list[float], list[float]]:
    ang = [math.radians(90 + 60 * k) for k in range(7)]
    return [cx + r * math.cos(a) for a in ang], [cy + r * math.sin(a) for a in ang]


def metrica_por_estado(df: pd.DataFrame, metrica: str) -> pd.Series:
    sp = df.drop_duplicates(["estado_id", "sp_id"])
    if metrica == "endemicas":
        sp = sp[sp["endemica"]]
    elif metrica == "riesgo":
        sp = sp[sp["nom059"] != ""]
    elif metrica == "registros":
        return df.groupby("estado_id")["n"].sum()
    return sp.groupby("estado_id")["sp_id"].nunique()


def mapa_hex(df: pd.DataFrame, estados: pd.DataFrame, metrica: str, estado_sel) -> go.Figure:
    valores = metrica_por_estado(df, metrica)
    e = estados.copy()
    e["v"] = e["estado_id"].map(valores).fillna(0).astype(int)
    vmax = max(int(e["v"].max()), 1)
    R = 1 / math.sqrt(3)
    e["x"] = e["col"] + np.where(e["fila"] % 2 == 1, 0.5, 0.0)
    e["y"] = -e["fila"] * 1.5 * R
    fig = go.Figure()
    for _, r in e.iterrows():
        frac = r.v / vmax
        if r.v == 0:
            color = MUSGO
        else:
            idx = min(int(frac * (len(SECUENCIAL) - 1) + 0.5), len(SECUENCIAL) - 1)
            color = SECUENCIAL[idx]
        xs, ys = _hexagono(r.x, r.y, R * 0.94)
        sel = estado_sel is not None and int(estado_sel) == int(r.estado_id)
        fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", fillcolor=color, mode="lines",
                                 line=dict(color=LUNA if sel else SOTOBOSQUE, width=3 if sel else 1),
                                 hoverinfo="skip", showlegend=False))
    claro = e["v"] / vmax > 0.55
    fig.add_trace(go.Scatter(
        x=e["x"], y=e["y"], mode="markers+text",
        marker=dict(size=38, color="rgba(0,0,0,0.01)"),
        text=[f"<b>{a}</b><br>{v:,}" for a, v in zip(e["abrev"], e["v"])],
        textfont=dict(family=FUENTE_DATOS, size=11, color=[NOCHE if c else LUNA for c in claro]),
        customdata=np.stack([e["estado_id"], e["estado"], e["v"]], axis=-1),
        hovertemplate="<b>%{customdata[1]}</b><br>%{customdata[2]:,}<extra></extra>",
        showlegend=False,
    ))
    fig.update_xaxes(visible=False, range=[-0.8, 9.3])
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1, range=[-4.9, 0.7])
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=0, b=0), dragmode=False)
    return fig


# ---------------------------------------------------------------- 3. Matriz de riesgo
NOM_FILAS = ["E", "P", "A", "Pr", ""]
NOM_CORTA = {"": "Sin categoría", "Pr": "Pr · Protección especial", "A": "A · Amenazada",
             "P": "P · En peligro", "E": "E · Prob. extinta"}


def matriz_riesgo(df: pd.DataFrame, riesgo_sel) -> go.Figure:
    sp = df.drop_duplicates("sp_id")
    if sp.empty:
        return vacia()
    tab = (sp.groupby(["nom059", "iucn"], observed=True).size().unstack(fill_value=0)
             .reindex(index=NOM_FILAS, columns=IUCN_ORDEN, fill_value=0))
    z = tab.values.astype(float)
    zlog = np.where(z > 0, np.log10(z + 1), np.nan)  # color logarítmico: una celda (~350 spp.) no aplasta al resto
    texto = np.where(z > 0, z.astype(int).astype(str), "")
    hover = [[f"<b>{int(z[i, j])} especies</b><br>NOM-059: {NOM_ETIQUETA[n]}<br>UICN: {IUCN_ETIQUETA[u]}"
              for j, u in enumerate(IUCN_ORDEN)] for i, n in enumerate(NOM_FILAS)]
    fig = go.Figure(go.Heatmap(
        z=zlog, x=IUCN_ORDEN, y=[NOM_CORTA[n] for n in NOM_FILAS], text=texto, texttemplate="%{text}",
        textfont=dict(family=FUENTE_DATOS, size=13), customdata=hover, hovertemplate="%{customdata}<extra></extra>",
        colorscale=ESCALA, showscale=False, xgap=3, ygap=3, zmin=0, zmax=np.nanmax(zlog) if np.isfinite(np.nanmax(zlog)) else 1,
    ))
    if riesgo_sel:
        i = NOM_FILAS.index(riesgo_sel["nom"])
        j = IUCN_ORDEN.index(riesgo_sel["iucn"])
        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5, line=dict(color=LUNA, width=3))
    fig.update_xaxes(side="top", tickfont=dict(family=FUENTE_DATOS, size=12, color=LUNA), showgrid=False, automargin=True)
    fig.update_yaxes(tickfont=dict(family=FUENTE_TEXTO, size=12, color=LUNA), showgrid=False, autorange="reversed", automargin=True)
    fig.add_annotation(text="UICN (global) →", x=0, y=1.13, xref="paper", yref="paper", xanchor="left", showarrow=False,
                       font=dict(family=FUENTE_DATOS, size=10, color=NIEBLA))
    fig.add_annotation(text="↓ NOM-059 (México)", x=-0.01, y=1.13, xref="paper", yref="paper", xanchor="right", showarrow=False,
                       font=dict(family=FUENTE_DATOS, size=10, color=NIEBLA))
    fig.update_layout(height=340, margin=dict(l=190, r=8, t=56, b=8))
    return fig


# ---------------------------------------------------------------- 4. Los olvidados
SILENCIO_MAX_REGISTROS = 20   # "zona de silencio": menos de N registros…
SILENCIO_ANIO = 2000          # …y ninguno desde este año
def tabla_especies(df: pd.DataFrame, especies: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("sp_id")
    con_anio = df[df["anio"] > 0].groupby("sp_id")["anio"]
    t = pd.DataFrame({"registros": g["n"].sum(), "ultimo": con_anio.max(), "primero": con_anio.min(),
                      "estados": g["estado_id"].nunique()}).reset_index()
    return t.merge(especies, on="sp_id", how="left")


def dispersion_olvidadas(t: pd.DataFrame, especie_sel) -> go.Figure:
    t = t.dropna(subset=["ultimo"])
    if t.empty:
        return vacia()
    fig = go.Figure()
    fig.add_shape(type="rect", x0=ANIO_MIN, x1=SILENCIO_ANIO, y0=0.8, y1=SILENCIO_MAX_REGISTROS, layer="below",
                  fillcolor="rgba(242,179,61,0.06)", line=dict(color="rgba(242,179,61,0.45)", width=1, dash="dot"))
    fig.add_annotation(x=ANIO_MIN + 3, y=math.log10(SILENCIO_MAX_REGISTROS),
                       text=f"ZONA DE SILENCIO · menos de {SILENCIO_MAX_REGISTROS} registros y ninguno desde {SILENCIO_ANIO}",
                       showarrow=False, xanchor="left", yanchor="bottom", font=dict(family=FUENTE_DATOS, size=10, color=OJO))
    for cat in ["", "Pr", "A", "P", "E"]:
        s = t[t["nom059"] == cat]
        if s.empty:
            continue
        fig.add_trace(go.Scatter(
            x=s["ultimo"], y=s["registros"], mode="markers", name=NOM_ETIQUETA[cat],
            marker=dict(size=7 if cat == "" else 10, color=NOM_COLOR[cat], opacity=0.55 if cat == "" else 0.95,
                        line=dict(color=SOTOBOSQUE, width=1.5)),
            customdata=np.stack([s["sp_id"], s["especie"], s["nombre_comun"].replace("", "—"), s["primero"].fillna(0).astype(int)], axis=-1),
            hovertemplate="<b><i>%{customdata[1]}</i></b><br>%{customdata[2]}<br>%{y:,} registros · %{customdata[3]}–%{x}<extra></extra>",
        ))
    if especie_sel is not None and int(especie_sel) in set(t["sp_id"]):
        r = t[t["sp_id"] == int(especie_sel)].iloc[0]
        fig.add_trace(go.Scatter(x=[r.ultimo], y=[r.registros], mode="markers", hoverinfo="skip", showlegend=False,
                                 marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(color=LUNA, width=2.5))))
        fig.add_annotation(x=r.ultimo, y=math.log10(r.registros), text=f"<i>{r.especie}</i>", showarrow=True, arrowcolor=LUNA,
                           ax=-40, ay=-30, font=dict(color=LUNA, size=12))
    fig.update_xaxes(title=dict(text="Año del registro más reciente", font=dict(size=12, color=NIEBLA)), range=[ANIO_MIN - 2, ANIO_MAX + 4])
    ymax = math.log10(max(float(t["registros"].max()), 30)) + 0.15
    fig.update_yaxes(type="log", range=[-0.1, ymax], tickvals=[1, 10, 100, 1000, 10000], ticktext=["1", "10", "100", "1 mil", "10 mil"],
                     title=dict(text="Registros totales (escala log)", font=dict(size=12, color=NIEBLA)))
    fig.update_layout(height=440, legend=dict(y=-0.22), margin=dict(l=70, r=8, t=8, b=8))
    return fig


# ---------------------------------------------------------------- 5. ¿Quién mira?
def flujo_origen(df: pd.DataFrame, filtros: dict, modo: str) -> go.Figure:
    d = df[df["anio"] >= ANIO_MIN]
    if d.empty:
        return vacia()
    tab = d.groupby(["anio", "origen"])["n"].sum().unstack(fill_value=0).reindex(
        index=range(ANIO_MIN, ANIO_MAX + 1), columns=list(ORIGENES), fill_value=0)
    tab = tab.rolling(3, center=True, min_periods=1).mean()  # media móvil de 3 años: suaviza picos de campañas
    origen_sel = filtros.get("origen")
    fig = go.Figure()
    for o in ORIGENES:
        activo = origen_sel is None or int(origen_sel) == o
        fig.add_trace(go.Scatter(
            x=tab.index, y=tab[o], name=ORIGENES[o], stackgroup="uno", groupnorm="percent" if modo == "pct" else "",
            mode="lines", line=dict(width=0.6, color=SOTOBOSQUE), fillcolor=ORIGEN_COLOR[o] if activo else MUSGO,
            opacity=1 if activo else 0.4,
            hovertemplate=f"<b>{ORIGENES[o]}</b><br>%{{x}}: %{{y:,.0f}}{'%' if modo == 'pct' else ' registros/año'}<extra></extra>",
        ))
    a, b = filtros.get("anios") or [ANIO_MIN, ANIO_MAX]
    if not es_rango_completo([a, b]):
        fig.add_vrect(x0=a, x1=b, fillcolor="rgba(232,228,216,0.06)", line=dict(color=LUNA, width=1, dash="dot"), layer="above")
    fig.add_vline(x=2013, line=dict(color=OJO, width=1, dash="dot"))
    fig.add_annotation(x=2013, y=1, yref="paper", text="2013 · nace NaturaLista", showarrow=False, xanchor="right",
                       yanchor="top", xshift=-6, font=dict(family=FUENTE_DATOS, size=10, color=OJO))
    fig.update_xaxes(range=[ANIO_MIN, ANIO_MAX], showgrid=False)
    fig.update_yaxes(ticksuffix="%" if modo == "pct" else "", rangemode="tozero")
    fig.update_layout(height=380, hovermode="x unified", legend=dict(y=-0.14, x=0, traceorder="normal"), margin=dict(l=56, r=8, t=8, b=8))
    fig.update_yaxes(tickformat=",.0f" if modo != "pct" else None)
    return fig


# ---------------------------------------------------------------- Ficha de campo (mini)
def mini_decadas(df_sp: pd.DataFrame) -> go.Figure:
    d = df_sp[df_sp["anio"] > 0].assign(dec=lambda x: (x["anio"] // 10) * 10).groupby("dec")["n"].sum()
    if d.empty:
        return vacia("Sin registros fechados")
    d = d.reindex(range(int(d.index.min()), int(d.index.max()) + 1, 10), fill_value=0)
    fig = go.Figure(go.Bar(x=d.index, y=d.values, marker=dict(color=SECUENCIAL[3], cornerradius=3),
                           hovertemplate="Década de %{x}: %{y:,} registros<extra></extra>"))
    fig.update_layout(height=120, bargap=0.25, margin=dict(l=0, r=0, t=4, b=0))
    fig.update_yaxes(visible=False)
    fig.update_xaxes(showgrid=False, tickfont=dict(size=9), dtick=20 if len(d) > 8 else 10)
    return fig


def barra_origen(df_sp: pd.DataFrame) -> go.Figure:
    d = df_sp.groupby("origen")["n"].sum()
    tot = d.sum()
    fig = go.Figure()
    for o in ORIGENES:
        v = d.get(o, 0)
        if v == 0:
            continue
        fig.add_trace(go.Bar(x=[100 * v / tot], y=[""], orientation="h", name=ORIGENES[o],
                             marker=dict(color=ORIGEN_COLOR[o], line=dict(color=SOTOBOSQUE, width=2)),
                             hovertemplate=f"{ORIGENES[o]}: %{{x:.0f}}% ({v:,})<extra></extra>"))
    fig.update_layout(barmode="stack", height=46, showlegend=False, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_xaxes(visible=False, range=[0, 100])
    fig.update_yaxes(visible=False)
    return fig
