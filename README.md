# Lo que no vemos al cerrar los ojos por México

**Online panel:** <https://mamiferos-mx-9irw.onrender.com>

Narrative, interactive **Dash** panel about the mammals of Mexico, built on the March 2026 cut of the **SNIB–CONABIO** mammal specimen database (1,000,085 records). The panel interface is in Spanish; the documentation is in English.

- **Author:** Diego De Gante Pérez · 2309067@upy.edu.mx
- **Course:** Visual Modelling, 9th term · Universidad Politécnica de Yucatán · Professor Victor Alejandro Ortiz Santiago
- **Audience:** the course professor, a data engineer learning about Mexico's mammal fauna.
- **Story:** 5 chapters: Who are they? → Where do they live? → Which are at risk? → The ones almost nobody has seen → Who is watching them? → call to action (NaturaLista).
- **Data-level interactivity:** a single filter state (`dcc.Store`) with cross-filtering. Every click (taxon, state, risk cell, origin, period) re-queries the data behind **all** views.

## Documentation and notebook

- `docs/documentacion_en.pdf`: requirements, objectives, UML design, data architecture, tests and project memory (LaTeX source in `docs/documentacion_en.tex`).
- `notebooks/Mamiferos_MX_Notebook.ipynb`: reproduces the whole project on Google Colab (download, profiling, ETL, findings, tests) and shows the panel inside the notebook. In Colab: *File → Upload notebook*, then *Runtime → Run all*.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python app.py                        # http://localhost:8050
pytest -v                            # 15 tests
```

The processed data (`data/processed/*.parquet`, 264 KB) is included, so the 2 GB source is not needed to run the panel.

## Rebuild the data (optional)

```bash
bash etl/descargar.sh                # downloads the SNIB zip into data/raw/
python etl/etl.py                    # writes data/processed/ and etl_log.json
```

## Deployment

Deployed on Render (free plan) from `render.yaml`: build `pip install -r requirements.txt`, start `gunicorn app:server --workers 1 --threads 8 --timeout 60 --bind 0.0.0.0:$PORT`. The free service sleeps after 15 minutes without traffic and takes about a minute to wake up.

## Structure

```
app.py                 entry point (server = app.server)
etl/etl.py             extraction, cleaning and star schema
data/processed/        fact_registros, dim_especie, dim_estado (.parquet) + etl_log.json
src/data.py            loading and cross-filtering
src/figures.py         one function per visualization
src/layout.py          narrative structure
src/callbacks.py       interaction and dynamic texts
src/theme.py           palette, typefaces, Plotly template
assets/                CSS and self-hosted fonts
tests/test_panel.py    tests TC-01..TC-15
docs/                  documentation (PDF + LaTeX), UML diagrams, screenshots
notebooks/             Mamiferos_MX_Notebook.ipynb
```

Data: CONABIO (2026), SNIB, mammal specimens, 2026-03-01 cut. Per-project licenses are listed in `mamiferoslicencia.csv` inside the original zip.
