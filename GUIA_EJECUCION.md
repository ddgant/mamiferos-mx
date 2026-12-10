---
title: "Guía para correr y publicar el panel"
subtitle: "Lo que no vemos al cerrar los ojos por México (Dash)"
author: "Diego De Gante Pérez · 2309067@upy.edu.mx"
---

# 0. Resumen rápido

| ¿Qué quieres hacer? | Dónde | ¿El link se puede compartir? | ¿Dura? |
|---|---|---|---|
| Probarlo y hacer la modificación en vivo | Tu computadora | No (sólo `localhost`) | Mientras lo tengas abierto |
| Correr todo el proyecto y ver el panel en el notebook | Google Colab (notebook de entrega) | Sí, con el túnel opcional | Sólo mientras Colab esté abierto |
| **Entregarlo (lo que pide la rúbrica)** | **Render** (gratis) | **Sí** | **Sí, permanente** |

Google Colab **no es un servicio de hosting**: es un cuaderno que se apaga cuando cierras la pestaña o cuando pasa un rato sin uso, y el link cambia cada vez. Sirve para enseñar el panel rápido, pero para la entrega en línea usa **Render** (sección 3). Es gratis y no necesitas saber de servidores.

---

# 1. Correr el panel en tu computadora

**Necesitas:** Python 3.11 o más reciente ([python.org](https://www.python.org/downloads/); en Windows marca *"Add Python to PATH"* al instalar) y el archivo `mamiferos-mx.zip` descomprimido.

1. Abre una terminal **dentro de la carpeta `mamiferos-mx`**.
   *Windows:* abre la carpeta en el Explorador, escribe `cmd` en la barra de direcciones y presiona Enter. *VS Code:* `Archivo > Abrir carpeta` y luego `Terminal > Nueva terminal`.
2. Crea un entorno virtual e instala dependencias (sólo la primera vez):

   **Windows**
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements-dev.txt
   ```
   **macOS / Linux**
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```
3. Arranca el panel:
   ```
   python app.py
   ```
   Abre <http://localhost:8050> en tu navegador. Para detenerlo, presiona `Ctrl + C` en la terminal.
4. (Opcional) Corre las pruebas: `pytest -v`; deben salir **15 passed**.

**Para la modificación en vivo de la presentación** arráncalo en modo desarrollo: así, al guardar un archivo, el panel se recarga solo.

- Windows (cmd): primero `set DEBUG=1` y luego `python app.py`
- Windows (PowerShell): `$env:DEBUG="1"; python app.py`
- macOS / Linux: `DEBUG=1 python app.py`

> Las siguientes veces sólo necesitas activar el entorno (`.venv\Scripts\activate` o `source .venv/bin/activate`) y correr `python app.py`.

---

# 2. Correr el proyecto completo en Google Colab (notebook de entrega)

El notebook `notebooks/Entrega_Mamiferos_MX.ipynb` es **autocontenido**: no necesita el zip ni GitHub. Descarga los datos del SNIB, corre el perfilado y el ETL, muestra los hallazgos y las gráficas, levanta el panel **dentro del notebook** y corre las pruebas.

1. Entra a <https://colab.research.google.com>, ve a `Archivo > Subir cuaderno` y elige `Entrega_Mamiferos_MX.ipynb`.
2. Menú `Entorno de ejecución > Ejecutar todas`. Tarda entre 5 y 8 minutos, sobre todo por la descarga de 373 MB del SNIB.
3. En la **sección 11** aparece el panel interactivo dentro del notebook. Desplázate dentro del recuadro y prueba los clics que se indican ahí.
   - Para verlo en pantalla completa, cambia `MODO = "external"` en esa celda y vuelve a ejecutarla. Colab da un enlace que sólo funciona con tu sesión.
4. **Link público temporal (opcional):** en la sección 13 cambia `CREAR_ENLACE = True` y ejecuta esa celda. Imprime un link `https://….trycloudflare.com` que puedes compartir.

**Limitaciones:** el panel y el link sólo funcionan mientras la sesión de Colab esté abierta, y el link cambia cada vez. Para la URL permanente que pide la rúbrica usa Render (sección 3).

**Si la descarga del SNIB falla:** descarga el zip a mano desde <http://www.snib.mx/ejemplares/mamiferos.20260301.sqlite.zip>, súbelo en el panel de archivos de Colab a `mamiferos/data/raw/` con el nombre `mamiferos.zip` y vuelve a ejecutar desde la sección 3.

---

# 3. Publicarlo en línea de forma permanente (Render, gratis)

Render toma tu código de GitHub, lo instala y te da una URL fija del tipo `https://mamiferos-mx.onrender.com`. El repositorio ya trae todo lo que Render necesita (`render.yaml`, `Procfile`, `requirements.txt`, `.python-version`).

## 3.1 Subir el proyecto a GitHub

**Opción A, desde la página (sin comandos):**

1. Crea una cuenta en <https://github.com> si no tienes.
2. Arriba a la derecha: `+` y luego *New repository*. Nombre: `mamiferos-mx`. Márcalo como **Public**. **No** marques *Add a README*. Clic en *Create repository*.
3. En la página del repositorio vacío, clic en *uploading an existing file*.
4. Abre la carpeta `mamiferos-mx` en tu computadora, selecciona **todo su contenido** (las carpetas `src`, `data`, `assets`, etc. y los archivos sueltos, no la carpeta misma) y arrástralo a la página. Espera a que terminen de cargar y clic en *Commit changes*.
5. Revisa que en la raíz del repositorio se vean `app.py`, `render.yaml`, `.python-version` y la carpeta `data`. *En Mac*, los archivos que empiezan con punto están ocultos: presiona `Cmd + Shift + .` en Finder para verlos y seleccionarlos también.

**Opción B, con git (el zip ya trae un commit hecho):**

```
cd mamiferos-mx
git remote add origin https://github.com/TU-USUARIO/mamiferos-mx.git
git push -u origin main
```

## 3.2 Crear el servicio en Render

1. Entra a <https://render.com> y regístrate con **"Sign in with GitHub"**. Autoriza el acceso a tu repositorio `mamiferos-mx`.
2. Clic en `+ New > Blueprint`, elige el repositorio `mamiferos-mx` y clic en *Apply*. Render lee `render.yaml` y configura todo solo.
   *Si no te aparece Blueprint:* `+ New > Web Service` > elige el repositorio y llena:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:server --workers 1 --threads 8 --timeout 60 --bind 0.0.0.0:$PORT`
   - **Instance Type:** Free
3. Espera a que el log diga *"Your service is live"* (unos 3–5 minutos la primera vez).
4. Copia la URL que aparece arriba (ej. `https://mamiferos-mx.onrender.com`). **Esa es la que entregas** y la que va en el documento (sección 6.1).

## 3.3 Cosas que debes saber del plan gratuito

- Si nadie entra durante **15 minutos**, Render apaga el servicio, y la siguiente visita tarda alrededor de **un minuto** en despertarlo. **Abre la URL un par de minutos antes de presentar** y déjala abierta.
- Cada vez que subas cambios a GitHub, Render vuelve a publicar automáticamente.
- Si algo falla, revisa la pestaña **Logs** del servicio en Render.

## 3.4 ¿Y otras plataformas?

- **Hugging Face Spaces:** ya no es opción gratuita para este caso, porque crear un Space con Docker o Gradio ahora requiere plan de pago (sólo los Spaces estáticos son gratis), y Dash necesita un servidor.
- **Google Colab:** sirve para demos (sección 2), pero no como hosting.

---

# 4. Qué entregar

1. **El código:** link al repositorio de GitHub (o el zip).
2. **El acceso en línea:** la URL de Render.
3. **La documentación:** `docs/documentacion_es.pdf` (en inglés: `docs/documentacion_en.pdf`).
4. **El notebook:** `notebooks/Entrega_Mamiferos_MX.ipynb`.

---

# 5. Problemas comunes

| Síntoma | Solución |
|---|---|
| `python` no se reconoce (Windows) | Reinstala Python marcando *Add Python to PATH*, o usa `py` en lugar de `python`. |
| `ModuleNotFoundError: No module named 'dash'` | No activaste el entorno virtual. Actívalo y repite `pip install -r requirements-dev.txt`. |
| `Address already in use` / puerto ocupado | Ya hay otro panel corriendo. Ciérralo con `Ctrl + C` o usa otro puerto: en Windows `set PORT=8051` y luego `python app.py`; en macOS/Linux `PORT=8051 python app.py`. |
| Render: *Build failed* | Revisa que `requirements.txt` y `app.py` estén en la **raíz** del repositorio, no dentro de otra carpeta. |
| Render: la página tarda mucho | Está despertando del modo de reposo; espera alrededor de un minuto. |
| Colab: no aparece el link | Vuelve a ejecutar la celda de la sección 13. Si sigue sin aparecer, revisa `/content/tunel.log`. |
| Colab: el panel de la sección 11 sale en blanco | Espera unos segundos y vuelve a ejecutar esa celda, o usa `MODO = "external"`. |
| Se ve sin estilos | Falta la carpeta `assets` en el repositorio; súbela completa. |
