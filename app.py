"""Punto de entrada. En producción: gunicorn app:server"""
import os

from dash import Dash

from src import callbacks, layout

app = Dash(__name__, title="Lo que no vemos al cerrar los ojos por México",
           meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"},
                      {"name": "description", "content": "Panel interactivo sobre los mamíferos de México con datos del SNIB-CONABIO."}])
app.layout = layout.construir
callbacks.registrar(app)
server = app.server

if __name__ == "__main__":
    app.run(debug=os.environ.get("DEBUG", "0").strip() == "1", host="0.0.0.0", port=int(os.environ.get("PORT", "8050").strip()))
