"""Capa de datos: carga del modelo estrella y filtrado cruzado.

El panel trabaja sobre una tabla de hechos pre-agregada (~93 mil filas) unida en
memoria con la dimensión de especies. Cada gráfica pide los datos filtrados por
todos los filtros activos *excepto el suyo* (`excluir=`), patrón clásico de
cross-filtering: así la gráfica que originó la selección conserva el contexto y
el usuario puede cambiar de opinión sin reiniciar.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
ANIO_MIN, ANIO_MAX = 1850, 2024

ORIGENES = {
    0: "Colección científica", 1: "Ciencia ciudadana", 2: "Observación de especialistas",
    3: "Fototrampeo y sensores", 4: "Literatura científica",
}
PAISAJES = {0: "Vegetación natural", 1: "Vegetación secundaria", 2: "Transformado", 3: "Sin dato"}
NIVELES = ["orden", "familia", "genero"]

FILTROS_VACIOS: dict = {
    "taxon": None,        # {"nivel": "orden"|"familia"|"genero", "valor": str}
    "estado": None,       # int estado_id
    "anios": [ANIO_MIN, ANIO_MAX],
    "origen": None,       # int
    "riesgo": None,       # {"nom": str, "iucn": str}
    "endemicas": False,
}


@lru_cache(maxsize=1)
def cargar(data_dir: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    d = Path(data_dir) if data_dir else DATA_DIR
    fact = pd.read_parquet(d / "fact_registros.parquet")
    especies = pd.read_parquet(d / "dim_especie.parquet")
    estados = pd.read_parquet(d / "dim_estado.parquet")
    cols = ["sp_id", "orden", "familia", "genero", "endemica", "nom059", "iucn"]
    hechos = fact.merge(especies[cols], on="sp_id", how="left", validate="many_to_one")
    for c in ["orden", "familia", "genero", "nom059", "iucn"]:
        hechos[c] = hechos[c].astype("category")
    return hechos, especies, estados


def es_rango_completo(anios) -> bool:
    return anios is None or (int(anios[0]) <= ANIO_MIN and int(anios[1]) >= ANIO_MAX)


def aplicar_filtros(df: pd.DataFrame, f: dict | None, excluir: set[str] = frozenset()) -> pd.DataFrame:
    """Devuelve las filas de hechos que cumplen los filtros activos, salvo los de `excluir`."""
    f = {**FILTROS_VACIOS, **(f or {})}
    m = pd.Series(True, index=df.index)
    if f["taxon"] and "taxon" not in excluir:
        m &= df[f["taxon"]["nivel"]] == f["taxon"]["valor"]
    if f["estado"] is not None and "estado" not in excluir:
        m &= df["estado_id"] == int(f["estado"])
    if not es_rango_completo(f["anios"]) and "anios" not in excluir:
        a, b = map(int, f["anios"])
        m &= df["anio"].between(a, b)  # registros sin año (-1) quedan fuera al acotar el periodo
    if f["origen"] is not None and "origen" not in excluir:
        m &= df["origen"] == int(f["origen"])
    if f["riesgo"] and "riesgo" not in excluir:
        m &= (df["nom059"] == f["riesgo"]["nom"]) & (df["iucn"] == f["riesgo"]["iucn"])
    if f["endemicas"] and "endemicas" not in excluir:
        m &= df["endemica"]
    return df[m]


def resumen(df: pd.DataFrame) -> dict:
    sp = df.drop_duplicates("sp_id")
    n_sp = len(sp)
    return {
        "especies": n_sp,
        "endemicas": int(sp["endemica"].sum()),
        "pct_endemicas": (sp["endemica"].mean() * 100) if n_sp else 0.0,
        "en_nom": int((sp["nom059"] != "").sum()),
        "registros": int(df["n"].sum()),
    }


def describir_filtros(f: dict, especies: pd.DataFrame, estados: pd.DataFrame) -> list[tuple[str, str]]:
    """Lista (clave, texto) de los filtros activos, para las 'chips' de contexto."""
    from .theme import IUCN_ETIQUETA, NOM_ETIQUETA
    f = {**FILTROS_VACIOS, **(f or {})}
    out = []
    if f["taxon"]:
        out.append(("taxon", f"{f['taxon']['nivel'].capitalize()}: {f['taxon']['valor']}"))
    if f["estado"] is not None:
        nombre = estados.set_index("estado_id").loc[int(f["estado"]), "estado"]
        out.append(("estado", nombre))
    if not es_rango_completo(f["anios"]):
        out.append(("anios", f"{f['anios'][0]}–{f['anios'][1]}"))
    if f["origen"] is not None:
        out.append(("origen", ORIGENES[int(f["origen"])]))
    if f["riesgo"]:
        out.append(("riesgo", f"NOM: {NOM_ETIQUETA[f['riesgo']['nom']]} · UICN: {IUCN_ETIQUETA[f['riesgo']['iucn']]}"))
    if f["endemicas"]:
        out.append(("endemicas", "Sólo endémicas"))
    return out
