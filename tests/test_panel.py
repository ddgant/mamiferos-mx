"""Matriz de pruebas del panel (TC-01 … TC-15). Ejecutar: pytest -v"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etl.etl import EXOTICAS_NO_MARCADAS, IUCN_VALIDAS
from src import figures as fg
from src.callbacks import nuevo_estado_filtros
from src.data import ANIO_MAX, ANIO_MIN, DATA_DIR, FILTROS_VACIOS, aplicar_filtros, cargar, resumen

H, E, S = cargar()
LOG = json.loads((DATA_DIR / "etl_log.json").read_text())


# ------------------------------------------------------------------ ETL y modelo de datos
def test_tc01_conservacion_de_registros():
    """La agregación del ETL no pierde ni duplica registros."""
    assert int(H["n"].sum()) == LOG["05_registros_nativos"] == LOG["11_registros_en_fact"]


def test_tc02_integridad_referencial():
    assert set(H["sp_id"]).issubset(set(E["sp_id"]))
    assert set(H["estado_id"]).issubset(set(S["estado_id"]))
    assert E["sp_id"].is_unique and len(S) == 33


def test_tc03_sin_exoticas_ni_subgeneros():
    assert not E["especie"].isin(EXOTICAS_NO_MARCADAS).any()
    assert not E["especie"].str.contains(r"\(").any()
    assert (E["especie"].str.count(" ") == 1).all()


def test_tc04_dominios_categoricos():
    assert set(E["nom059"]) <= {"", "Pr", "A", "P", "E"}
    assert set(E["iucn"]) <= set(IUCN_VALIDAS) | {"NE"}
    assert H["anio"].between(-1, ANIO_MAX).all()


# ------------------------------------------------------------------ Filtros cruzados
def test_tc05_sin_filtros_es_identidad():
    assert len(aplicar_filtros(H, FILTROS_VACIOS)) == len(H)


def test_tc06_filtro_estado_coincide_con_consulta_directa():
    f = {**FILTROS_VACIOS, "estado": 20}  # Oaxaca
    esperado = H.loc[H["estado_id"] == 20, "sp_id"].nunique()
    assert resumen(aplicar_filtros(H, f))["especies"] == esperado


def test_tc07_exclusion_propia_en_cross_filter():
    f = {**FILTROS_VACIOS, "estado": 20, "endemicas": True}
    a = aplicar_filtros(H, f, excluir={"estado"})
    b = aplicar_filtros(H, {**f, "estado": None})
    assert a.equals(b)


def test_tc08_periodo_excluye_sin_anio_y_respeta_rango():
    d = aplicar_filtros(H, {**FILTROS_VACIOS, "anios": [1990, 2010]})
    assert d["anio"].between(1990, 2010).all() and (d["anio"] != -1).all()


# ------------------------------------------------------------------ Máquina de estados de la interacción
def test_tc09_clic_repetido_en_estado_lo_suelta():
    clic = {"click": {"points": [{"customdata": [31, "Yucatán", 136]}]}}
    f1 = nuevo_estado_filtros(FILTROS_VACIOS, "g-mapa", clic, H)
    f2 = nuevo_estado_filtros(f1, "g-mapa", clic, H)
    assert f1["estado"] == 31 and f2["estado"] is None


def test_tc10_centro_del_sunburst_sube_un_nivel():
    f = nuevo_estado_filtros(FILTROS_VACIOS, "g-taxonomia", {"click": {"points": [{"id": "Rodentia/Cricetidae"}]}}, H)
    assert f["taxon"] == {"nivel": "familia", "valor": "Cricetidae"}
    f = nuevo_estado_filtros(f, "g-taxonomia", {"click": {"points": [{"id": "Rodentia/Cricetidae"}]}}, H)
    assert f["taxon"] == {"nivel": "orden", "valor": "Rodentia"}


def test_tc11_reinicio_y_quitar_chip():
    f = {**FILTROS_VACIOS, "estado": 7, "origen": 1, "anios": [2000, 2024]}
    assert nuevo_estado_filtros(f, {"type": "chip", "key": "origen"}, {}, H)["origen"] is None
    assert nuevo_estado_filtros(f, "btn-reset", {}, H) == FILTROS_VACIOS


# ------------------------------------------------------------------ Figuras y robustez
def test_tc12_combinacion_vacia_no_rompe():
    f = {**FILTROS_VACIOS, "estado": 1, "riesgo": {"nom": "E", "iucn": "EX"}}  # Aguascalientes × extintas
    d = aplicar_filtros(H, f)
    assert d.empty
    for fig in (fg.sunburst_taxonomia(d, f), fg.matriz_riesgo(d, None), fg.flujo_origen(d, f, "abs"),
                fg.dispersion_olvidadas(fg.tabla_especies(d, E), None)):
        assert fig.layout.annotations  # muestra el mensaje de "sin datos"


def test_tc13_todas_las_figuras_se_construyen():
    f = FILTROS_VACIOS
    figs = [fg.sunburst_taxonomia(H, f), fg.mapa_hex(H, S, "especies", None), fg.matriz_riesgo(H, None),
            fg.dispersion_olvidadas(fg.tabla_especies(H, E), 84), fg.flujo_origen(H, f, "pct")]
    assert all(len(fig.data) > 0 for fig in figs)


def test_tc14_servidor_responde():
    import app
    c = app.server.test_client()
    assert c.get("/").status_code == 200
    assert c.get("/_dash-layout").status_code == 200
    assert c.get("/_dash-dependencies").status_code == 200


def test_tc15_rendimiento_filtrado():
    """p95 del ciclo filtrar+resumir < 150 ms sobre 40 combinaciones aleatorias (requisito RNF-02)."""
    rng = np.random.default_rng(7)
    tiempos = []
    for _ in range(40):
        f = {**FILTROS_VACIOS, "estado": int(rng.integers(1, 34)) if rng.random() < .6 else None,
             "endemicas": bool(rng.random() < .3), "anios": sorted(rng.integers(ANIO_MIN, ANIO_MAX, 2).tolist())}
        t0 = time.perf_counter()
        for ex in ({"taxon"}, {"estado"}, {"riesgo"}, {"anios"}, set()):
            resumen(aplicar_filtros(H, f, excluir=ex))
        tiempos.append(time.perf_counter() - t0)
    assert np.percentile(tiempos, 95) < 0.15
