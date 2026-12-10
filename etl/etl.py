"""
ETL — Mamíferos de México (SNIB-CONABIO, corte 2026-03-01)

Extrae los ejemplares de mamíferos del archivo SQLite oficial del SNIB, los
limpia y los transforma en un modelo estrella pequeño (Parquet) que el panel
puede cargar en memoria dentro del plan gratuito de un servidor web.

Uso:
    python etl/etl.py --sqlite data/raw/mamiferos.sqlite --out data/processed

Salidas:
    fact_registros.parquet   grano: especie × estado × año × origen × paisaje  (n = registros)
    dim_especie.parquet      una fila por especie con taxonomía y estatus de riesgo
    dim_estado.parquet       32 entidades + "Mares e islas", con coordenadas de la rejilla hexagonal
    etl_log.json             conteos de cada paso (trazabilidad de las decisiones de limpieza)
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

COLUMNAS = [
    "idejemplar", "aniocolecta", "ordenvalido", "familiavalida", "generovalido",
    "especievalida", "nombrecomun", "iucn", "nom059", "cites", "endemismo",
    "prioritaria", "exoticainvasora", "ejemplarfosil", "procedenciaejemplar",
    "fuente", "institucion", "ambiente", "paismapa", "claveestadomapa",
    "estadomapa", "usvserieVII",
]

# Fuentes de ciencia ciudadana identificadas en el campo `fuente` / `institucion`
INAT_GBIF_UUID = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"  # iNaturalist research-grade en GBIF

ORIGENES = {  # código -> etiqueta (el orden es el del apilado en la línea de tiempo)
    0: "Colección científica",
    1: "Ciencia ciudadana",
    2: "Observación de especialistas",
    3: "Fototrampeo y sensores",
    4: "Literatura científica",
}

PAISAJES = {0: "Vegetación natural", 1: "Vegetación secundaria", 2: "Transformado", 3: "Sin dato"}

# Especies no nativas que el SNIB no marca en `exoticainvasora` (ejemplares de zoológico,
# ranchos cinegéticos o error de procedencia). Lista revisada a mano durante el perfilado.
EXOTICAS_NO_MARCADAS = {
    "Homo sapiens", "Antidorcas marsupialis", "Bos frontalis", "Boselaphus tragocamelus",
    "Bubalus bubalis", "Hippotragus equinus", "Litocranius walleri", "Oryx beisa",
    "Oryx gazella", "Dama dama", "Rucervus duvaucelii", "Rhinoceros unicornis",
    "Macaca arctoides", "Felis silvestris", "Melursus ursinus", "Chinchilla lanigera",
    "Mirounga leonina", "Arctocephalus galapagoensis", "Myrmecophaga tridactyla",
    "Nasua nasua", "Mazama gouazoubira", "Proechimys semispinosus",
}

NOM_ORDEN = {"": 0, "Pr": 1, "A": 2, "P": 3, "E": 4}
IUCN_VALIDAS = ["LC", "NT", "VU", "EN", "CR", "EW", "EX", "DD"]

# Rejilla hexagonal (fila, columna) diseñada a mano para conservar la vecindad geográfica.
ESTADOS = {
    1: ("Aguascalientes", "AGS", 2, 3), 2: ("Baja California", "BC", 0, 0),
    3: ("Baja California Sur", "BCS", 1, 0), 4: ("Campeche", "CAM", 4, 7),
    5: ("Coahuila", "COA", 0, 3), 6: ("Colima", "COL", 3, 1),
    7: ("Chiapas", "CHS", 5, 6), 8: ("Chihuahua", "CHH", 0, 2),
    9: ("Ciudad de México", "CDMX", 3, 4), 10: ("Durango", "DGO", 1, 2),
    11: ("Guanajuato", "GTO", 2, 4), 12: ("Guerrero", "GRO", 4, 2),
    13: ("Hidalgo", "HGO", 2, 6), 14: ("Jalisco", "JAL", 2, 2),
    15: ("Estado de México", "MEX", 3, 3), 16: ("Michoacán", "MICH", 3, 2),
    17: ("Morelos", "MOR", 4, 3), 18: ("Nayarit", "NAY", 2, 1),
    19: ("Nuevo León", "NL", 0, 4), 20: ("Oaxaca", "OAX", 4, 5),
    21: ("Puebla", "PUE", 4, 4), 22: ("Querétaro", "QRO", 2, 5),
    23: ("Quintana Roo", "QROO", 4, 8), 24: ("San Luis Potosí", "SLP", 1, 4),
    25: ("Sinaloa", "SIN", 1, 1), 26: ("Sonora", "SON", 0, 1),
    27: ("Tabasco", "TAB", 4, 6), 28: ("Tamaulipas", "TAM", 1, 5),
    29: ("Tlaxcala", "TLAX", 3, 5), 30: ("Veracruz", "VER", 3, 6),
    31: ("Yucatán", "YUC", 3, 8), 32: ("Zacatecas", "ZAC", 1, 3),
    33: ("Mares e islas", "MAR", 5, 1),
}


def clasificar_origen(proc: pd.Series, fuente: pd.Series, inst: pd.Series) -> pd.Series:
    ciudadana = fuente.eq("Naturalista") | fuente.eq(INAT_GBIF_UUID) | inst.str.contains("Happywhale", na=False)
    out = pd.Series(0, index=proc.index, dtype="int8")  # Preserved/Material/Living -> colección
    out[proc.eq("HumanObservation")] = 2
    out[proc.eq("HumanObservation") & ciudadana] = 1
    out[proc.eq("MachineObservation")] = 3
    out[proc.eq("MaterialCitation")] = 4
    return out


def clasificar_paisaje(usv: pd.Series) -> pd.Series:
    u = usv.fillna("").str.upper()
    out = pd.Series(0, index=u.index, dtype="int8")
    out[u.str.contains("SECUNDARIA")] = 1
    transf = r"AGRICULTURA|ASENTAMIENTOS|PASTIZAL CULTIVADO|PASTIZAL INDUCIDO|BOSQUE CULTIVADO|BOSQUE INDUCIDO|PALMAR INDUCIDO|ACUÍCOLA|DESPROVISTO"
    out[u.str.contains(transf)] = 2
    out[u.eq("") | u.str.contains("CUERPO DE AGUA|SIN VEGETACIÓN")] = 3
    return out


def nom_codigo(txt: str) -> str:
    m = re.search(r"\((Pr|A|P|E)\)", txt or "")
    return m.group(1) if m else ""


def iucn_codigo(txt: str) -> str:
    m = re.search(r"\((LC|NT|VU|EN|CR|EW|EX|DD)\)", txt or "")
    return m.group(1) if m else "NE"  # NE = no evaluada


def cites_codigo(txt: str) -> str:
    m = re.match(r"Apéndice (I{1,3})", txt or "")
    return m.group(1) if m else ""


NOMBRE_PREFERIDO = {  # especies emblemáticas cuyo nombre más conocido no es el más descriptivo
    "Panthera onca": "jaguar", "Phocoena sinus": "vaquita marina", "Puma concolor": "puma",
    "Tapirella bairdii": "tapir centroamericano", "Canis lupus": "lobo gris mexicano",
    "Alouatta pigra": "saraguato yucateco", "Alouatta villosa": "saraguato yucateco",
    "Alouatta palliata": "saraguato de manto", "Antilocapra americana": "berrendo",
    "Ursus americanus": "oso negro", "Odocoileus virginianus": "venado cola blanca",
    "Didelphis virginiana": "tlacuache norteño", "Procyon lotor": "mapache",
}


def separar_nombres(especie: str, textos: pd.Series) -> tuple[str, str]:
    """Devuelve (nombre común en español, nombres en lenguas originarias).

    El SNIB guarda los nombres en orden alfabético, así que el primero no es el más
    usado. Regla: nombre preferido curado; si no, el nombre más largo de hasta 32
    caracteres (suele ser el más específico, p. ej. "murciélago bigotudo de Parnell").
    """
    partes = sorted({p.strip() for t in textos for p in (t or "").split(",") if p.strip()})
    esp = [p for p in partes if "(" not in p]
    orig = [p for p in partes if "(" in p]
    if especie in NOMBRE_PREFERIDO:
        principal = NOMBRE_PREFERIDO[especie]
    else:
        candidatos = [p for p in esp if len(p) <= 32] or esp
        principal = max(candidatos, key=len) if candidatos else ""
    return principal, "; ".join(orig[:4])


def moda(s: pd.Series) -> str:
    s = s[s != ""]
    return s.mode().iat[0] if not s.empty else ""


def run(sqlite_path: Path, out: Path) -> dict:
    log: dict[str, int | str] = {}
    con = sqlite3.connect(sqlite_path)
    df = pd.read_sql(f"SELECT {', '.join(COLUMNAS)} FROM mamiferos", con)
    con.close()
    log["01_registros_snib_total"] = len(df)

    df = df[df["paismapa"] == "MEXICO"]
    log["02_registros_en_mexico"] = len(df)

    df = df[df["ejemplarfosil"] != "SI"]
    log["03_sin_fosiles"] = len(df)

    df["especie"] = df["especievalida"].str.split().str[:2].str.join(" ")
    df = df[df["especie"].str.count(" ") == 1]
    log["04_con_especie_valida"] = len(df)

    # Nombres a nivel subgénero, p. ej. "Sorex (Otisorex)": no identifican una especie
    df = df[~df["especie"].str.contains(r"\(", regex=True)]
    log["04b_sin_subgeneros"] = len(df)

    exoticas = set(df.loc[df["exoticainvasora"] != "", "especie"].unique()) | EXOTICAS_NO_MARCADAS
    log["05_especies_exoticas_excluidas"] = int(df["especie"].isin(exoticas).groupby(df["especie"]).any().sum())
    df = df[~df["especie"].isin(exoticas)]
    log["05_registros_nativos"] = len(df)

    # Dimensión estado: vacíos -> 33 "Mares e islas" (validado: 82 % son registros marinos)
    df["estado_id"] = df["claveestadomapa"].fillna(33).astype("int8")
    df["anio"] = df["aniocolecta"].fillna(-1).astype("int16")
    df.loc[(df["anio"] > 2024) | (df["anio"] < 1800), "anio"] = -1  # 2025 tiene sólo 11 registros: corte parcial
    log["06_registros_sin_anio"] = int((df["anio"] == -1).sum())

    df["origen"] = clasificar_origen(df["procedenciaejemplar"], df["fuente"], df["institucion"])
    df["paisaje"] = clasificar_paisaje(df["usvserieVII"])

    # ---------- dim_especie ----------
    df["nom"] = df["nom059"].map(nom_codigo)
    df["iucn_c"] = df["iucn"].map(iucn_codigo).where(df["iucn"] != "", "NE")
    df["cites_c"] = df["cites"].map(cites_codigo)
    g = df.groupby("especie")
    dim = pd.DataFrame({
        "orden": g["ordenvalido"].agg(moda),
        "familia": g["familiavalida"].agg(moda),
        "genero": g["generovalido"].agg(moda),
        "nombres_raw": g["nombrecomun"].agg(lambda s: tuple(s.unique())),
        "endemica": g["endemismo"].agg(lambda s: (s == "Endémica").mean() > 0.5),
        "nom059": g["nom"].agg(lambda s: max(s, key=lambda x: NOM_ORDEN[x])),
        "iucn": g["iucn_c"].agg(lambda s: moda(s[s != "NE"]) or "NE"),
        "cites": g["cites_c"].agg(moda),
        "prioritaria": g["prioritaria"].agg(lambda s: (s != "").any()),
        "ambiente": g["ambiente"].agg(moda),
    }).reset_index()
    nombres = pd.Series([separar_nombres(e, t) for e, t in zip(dim["especie"], dim["nombres_raw"])], index=dim.index)
    dim["nombre_comun"] = nombres.str[0]
    dim["nombres_originarios"] = nombres.str[1]
    dim = dim.drop(columns="nombres_raw").sort_values(["orden", "familia", "especie"]).reset_index(drop=True)
    dim.insert(0, "sp_id", dim.index.astype("int16"))
    log["07_especies_nativas"] = len(dim)
    log["08_especies_endemicas"] = int(dim["endemica"].sum())
    log["09_especies_en_nom059"] = int((dim["nom059"] != "").sum())

    # ---------- fact_registros ----------
    df = df.merge(dim[["sp_id", "especie"]], on="especie")
    fact = (df.groupby(["sp_id", "estado_id", "anio", "origen", "paisaje"], observed=True)
              .size().rename("n").reset_index())
    fact = fact.astype({"sp_id": "int16", "estado_id": "int8", "anio": "int16", "origen": "int8", "paisaje": "int8", "n": "int32"})
    log["10_filas_fact"] = len(fact)
    log["11_registros_en_fact"] = int(fact["n"].sum())
    assert log["11_registros_en_fact"] == log["05_registros_nativos"], "la agregación perdió registros"

    # ---------- dim_estado ----------
    est = pd.DataFrame([(k, *v) for k, v in ESTADOS.items()],
                       columns=["estado_id", "estado", "abrev", "fila", "col"]).astype({"estado_id": "int8"})

    out.mkdir(parents=True, exist_ok=True)
    fact.to_parquet(out / "fact_registros.parquet", index=False)
    dim.to_parquet(out / "dim_especie.parquet", index=False)
    est.to_parquet(out / "dim_estado.parquet", index=False)
    (out / "etl_log.json").write_text(json.dumps(log, indent=2, ensure_ascii=False))
    return log


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sqlite", type=Path, default=Path("data/raw/mamiferos.sqlite"))
    ap.add_argument("--out", type=Path, default=Path("data/processed"))
    a = ap.parse_args()
    for k, v in run(a.sqlite, a.out).items():
        print(f"{k:32s} {v:>10,}" if isinstance(v, int) else f"{k:32s} {v}")
