# Guía de presentación (5 min + 5 min de preguntas)

## Antes de entrar
- Abre la URL de Render (https://mamiferos-mx-9irw.onrender.com) **1–2 minutos antes** (el plan gratis tarda ~30–50 s en despertar).
- Ten abierto el repo en tu editor y una terminal con `python app.py` corriendo en local. Las modificaciones en vivo se hacen en local (recarga al guardar si corres con `DEBUG=1 python app.py`).
- Pantalla en 100 % de zoom; arranca con "Ver todo México".

## Guion (≈5 min)

**0:00–0:40 · Escenario y objetivo.**
"El panel se llama *Lo que no vemos al cerrar los ojos por México*. Como no se especificó un público, tomé como público a usted, profesor: un ingeniero en datos que está aprendiendo sobre la fauna de mamíferos de México. Por eso cada número del panel se recalcula con los filtros y se puede revisar en la tabla. El objetivo es que en menos de 5 minutos se lleve cuatro ideas: casi todos son roedores y murciélagos, 3 de cada 10 sólo viven aquí, hay especies protegidas que nadie ha registrado en décadas, y hoy la gente común produce la mayoría de los registros."

**0:40–1:10 · Diseño.** (en el hero)
"Como casi todos son nocturnos, el panel imita el cuadro de una cámara trampa: los ojos que brillan son el *eyeshine*. El ámbar es el único acento y significa 'los ojos que miran', por eso también es el color de la ciencia ciudadana y del botón final. Tipografías: Bricolage para titulares; Atkinson Hyperlegible, diseñada para baja visión, para leer bien en el proyector; y una monoespaciada que imita el sello de tiempo de la cámara. El nombre juega con la misma idea: lo que no vemos es lo que pasa de noche."

**1:10–3:30 · Demo de la historia + interactividad.** (un clic por capítulo)
1. Cap. 1: toca **Chiroptera**. "Mira la barra de arriba: el filtro aplica a todo el panel. El texto amarillo se reescribe con los datos."
2. Cap. 2: cambia a **Endémicas** y toca **Oaxaca**. "El mapa es hexagonal: cada estado pesa igual, así Tlaxcala o CDMX no desaparecen. No es un mapa de puntitos."
3. Quita las chips. Cap. 3: toca la celda **A × LC**. "Especies amenazadas en México que la UICN considera de preocupación menor. 59 % de las protegidas por la NOM están en LC global."
4. Cap. 4: toca un punto en la **zona de silencio** → la ficha de campo. "59 especies con menos de 20 registros y ninguno desde el 2000; 22 están protegidas."
5. Cap. 5: cambia a **Proporción** y elige **Ciencia ciudadana**. "Desde 2014, 72 % de los registros vienen de la gente. Por eso el cierre es un llamado a NaturaLista."

**3:30–4:40 · Arquitectura.** (muestra la Fig. 6 del documento o el árbol del repo)
"El SQLite del SNIB pesa 2 GB y tiene un millón de filas. Un ETL en pandas lo filtra a México, quita fósiles y exóticas y lo agrega en un modelo estrella de 264 KB: una tabla de hechos de 93 mil filas (especie × estado × año × origen × paisaje) y dos dimensiones. Eso va en el repo y Render lo sirve con gunicorn. En el servidor hay un solo `dcc.Store` con el estado de filtros. Cada gráfica pide los datos con todos los filtros **menos el suyo**, que es el patrón de cross-filtering: por eso puedo seleccionar Oaxaca y el mapa me sigue dejando cambiar de estado."

**4:40–5:00 · Cierre.** "Las 15 pruebas automatizadas pasan y filtrar tarda unos 10 ms. Todo el proceso se puede reproducir en el notebook de entrega, desde la descarga del SNIB hasta el panel."

## Modificaciones en vivo probables (chuleta)

| Te piden… | Archivo | Qué cambiar |
|---|---|---|
| Cambiar el color de acento | `src/theme.py` → `OJO` y `assets/style.css` → `--ojo` | Pon el mismo hex en ambos. |
| Cambiar la especie que abre la ficha | `src/layout.py` → `ESPECIE_INICIAL` | p. ej. `"Panthera onca"` |
| Cambiar la "zona de silencio" | `src/figures.py` → `SILENCIO_MAX_REGISTROS`, `SILENCIO_ANIO` | El texto y el conteo se actualizan solos. |
| Que el mapa muestre especies prioritarias | `src/figures.py` → `metrica_por_estado`: agrega `elif metrica == "prioritarias": sp = sp[sp["prioritaria"]]` (antes, agrega `"prioritaria"` a las columnas `cols` de `cargar()` en `src/data.py`); en `src/layout.py`, agrega la opción a `rb-metrica`; en `_texto_mapa` agrega la etiqueta. | |
| Empezar la línea de tiempo en 1900 | `src/data.py` → `ANIO_MIN = 1900` | Afecta slider, eje y filtros. |
| Suavizar más la línea de tiempo | `src/figures.py` → `flujo_origen`: `rolling(3, …)` → `rolling(5, …)` | |
| Ver 3 niveles en el sunburst | `src/figures.py` → `maxdepth=2` → `maxdepth=3` | |
| Escala lineal en la dispersión | `src/figures.py` → `dispersion_olvidadas`: quita `type="log"`, `tickvals`, y usa `y0=0` en la forma | |
| Cambiar un titular o texto | `src/layout.py` → argumentos de `capitulo(...)` | |
| Cambiar los colores de origen | `src/theme.py` → `ORIGEN_COLOR` y las clases `.punto.oN` de `style.css` | Revalida el contraste si cambias tonos. |
| Mostrar el mapa por número de registros al inicio | `src/layout.py` → `rb-metrica` `value="registros"` | |

## Preguntas que te pueden hacer
- **¿Por qué no un mapa geográfico?** Lo prohíbe la consigna (puntitos) y un coroplético exagera los estados grandes del norte; el hexagonal da igual peso a cada estado y lleva el valor escrito.
- **¿Por qué el estado "Mares e islas"?** 42 mil registros no tienen estado; 82 % son marinos. Tirarlos borraba a ballenas y delfines.
- **¿Más registros = más especies?** No necesariamente; el panel lo advierte en el capítulo 2 (sesgo de muestreo).
- **¿Por qué la NOM toma la categoría más severa?** Una especie puede aparecer con varias anotaciones; se elige la más severa por precaución (decisión documentada en la tabla de ETL).
- **¿Por qué un solo worker de gunicorn?** Con dos, el proceso usa 416 MB; el plan gratis tiene 512 MB.
- **¿Qué es interactivo "a nivel datos"?** Cada selección cambia la consulta (`aplicar_filtros`), no sólo el estilo: KPIs, textos y la tabla exportable cambian.
