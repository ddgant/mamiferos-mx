# Lo que no vemos al cerrar los ojos por México

**Panel en línea:** <https://mamiferos-mx-9irw.onrender.com>

Panel narrativo e interactivo en **Dash** sobre los mamíferos de México, construido con el corte 2026-03-01 de la base de ejemplares del **SNIB-CONABIO**.

- **Público:** jóvenes de 18 a 29 años que no estudian biología (campaña hipotética de CONABIO + kiosko de museo).
- **Historia:** 5 capítulos: ¿Quiénes son? → ¿Dónde viven? → ¿Cuáles están en riesgo? → Los que casi nadie ha visto → ¿Quién los está mirando? → Llamado a NaturaLista.
- **Interactividad a nivel de datos:** un solo estado de filtros (`dcc.Store`) con *cross-filtering*. Cada clic (taxón, estado, celda de riesgo, origen, periodo) vuelve a consultar los datos de **todas** las vistas.

Guía paso a paso (local, Google Colab y Render): **[GUIA_EJECUCION.md](GUIA_EJECUCION.md)**. Notebook de entrega (reproduce todo y muestra el panel en Colab): `notebooks/Entrega_Mamiferos_MX.ipynb`.

## Correr en local

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python app.py                                          # http://localhost:8050
pytest -v                                              # matriz de pruebas TC-01…TC-15
```

Los datos procesados (`data/processed/*.parquet`, 264 KB) ya vienen en el repo. No hace falta descargar los 2 GB para correr el panel.

## Regenerar los datos (opcional)

```bash
bash etl/descargar.sh          # descarga el zip del SNIB en data/raw/
python etl/etl.py              # escribe data/processed/ y etl_log.json
```

## Publicar en línea (Render, gratis)

1. Sube esta carpeta a un repositorio **público** de GitHub:
   ```bash
   git remote add origin https://github.com/<tu-usuario>/mamiferos-mx.git
   git push -u origin main
   ```
2. Entra a <https://render.com> → **New +** → **Blueprint** → elige el repositorio. Render lee `render.yaml` y crea el servicio.
   *(Otra opción: **New + → Web Service**, con Build `pip install -r requirements.txt` y Start `gunicorn app:server --workers 1 --threads 8 --timeout 60 --bind 0.0.0.0:$PORT`.)*
3. Espera a que termine el build (unos 3 a 5 min). La URL queda como `https://mamiferos-mx.onrender.com`.
4. En el plan gratuito el servicio se duerme tras 15 min sin visitas: **ábrelo un minuto antes de presentar**.

## Estructura

```
app.py                 punto de entrada (server = app.server)
etl/etl.py             extracción, limpieza y modelo estrella
src/data.py            carga y filtrado cruzado
src/figures.py         una función por visualización
src/layout.py          estructura narrativa
src/callbacks.py       interacción y textos dinámicos
src/theme.py           paleta, tipografías, plantilla Plotly
assets/                CSS y fuentes auto-hospedadas
tests/test_panel.py    pruebas
docs/                  documentación ES/EN (documentacion_es / documentacion_en, PDF + LaTeX), diagramas UML, capturas, guía de presentación
notebooks/             Entrega_Mamiferos_MX.ipynb (proyecto completo + panel inline en Colab)
```

Datos: CONABIO (2026), SNIB, ejemplares de mamíferos, corte 2026-03-01. Licencias por proyecto en `mamiferoslicencia.csv` del zip original.
