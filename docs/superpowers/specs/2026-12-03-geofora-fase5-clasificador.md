# GEOFORA · Fase 5 — Clasificador de temas

> Fecha: 2026-12-03 · Autor: Andrés · Estado: hecho y desplegado
> Responde al riesgo planteado en `2026-10-30-geofora-v3-design.md` §5: qué aporta un clasificador propio si GDELT ya trae etiquetas.

## 1. Qué hace

Cada noticia recibe uno de 8 temas. Con ellos se puede:
- filtrar las noticias de un país por tema, viendo cuántas hay de cada uno;
- ver el tema en cada noticia.

*(El 3/12 hubo también una barra de temas sobre el globo; Andrés la quitó el mismo día porque no le veía utilidad en la vista principal. El filtro queda solo en las noticias.)*

| Tema | Qué incluye |
|---|---|
| Política | Gobiernos, elecciones, partidos, leyes, diplomacia, sanciones |
| Conflicto y seguridad | Guerras, ataques armados, terrorismo, ejércitos, armas |
| Economía | Empresas, mercados, precios, empleo, comercio, energía |
| Sociedad | Crimen, policía, juicios, migración, educación, religión, sucesos |
| Salud | Enfermedades, hospitales, medicina, vacunas |
| Clima y medio ambiente | Tiempo extremo, desastres naturales, contaminación, naturaleza |
| Ciencia y tecnología | Internet, IA, ciberataques, espacio, investigación |
| Cultura y deporte | Cine, música, TV, famosos, libros, arte, deportes |

El deporte va con la cultura porque GDELT casi no tiene etiquetas de deporte: por separado, las reglas no podrían detectarlo y la comparación no sería justa.

## 2. Las tres opciones comparadas

1. **Reglas** (`app/topics.py`, `THEME_RULES`): unas 130 etiquetas de GDELT (V2Themes) con un tema y un peso cada una. Una etiqueta cuenta más si se repite o si aparece al principio del texto. Gana el tema con más puntos, si llega a un mínimo.
2. **Modelo propio:** regresión logística sobre n-gramas de 2 a 4 caracteres y palabras del **título**, en cualquier idioma.
   - Datos: 242.000 titulares de 14 días.
   - Etiquetas, sin etiquetar nada a mano (supervisión débil):
     - la sección del medio en la URL (`/deportes/`, `/politics/`, `/wirtschaft/`…: `scripts/topics_sections.py`), que puso la propia redacción;
     - si no hay sección, las reglas, pero solo cuando ganan con claridad.
   - Se entrena con 106.000 ejemplos, con un máximo de 20.000 por tema.
3. **Combinado:** el modelo y, cuando no está seguro (probabilidad < 0,35), las reglas.
   - La combinación y el umbral se eligieron con datos de desarrollo: 2.815 titulares del día de prueba con sección en la URL.
   - No se usó el conjunto de evaluación.

## 3. Evaluación

**Conjunto de evaluación:** 300 titulares elegidos al azar de un día que el modelo no vio (`data/topics/gold.jsonl`, `scripts/topics_gold_sample.py`).
- **Idiomas:** 111 en inglés, 60 en español y 129 en otros 28 idiomas.
- **Etiquetado:** a ciegas, sin ver lo que proponía ningún clasificador, con la opción «ninguno» para lo que no es noticia.
- **Quién etiquetó:** Claude (asistente de IA), a petición de Andrés. Es una limitación: para la memoria conviene que Andrés revise una muestra y se mida el acuerdo entre ambos.

**Métrica principal:** F1 macro sobre los 8 temas, de modo que cada tema pesa igual aunque haya pocos titulares de salud o clima. Se calcula con `python -m scripts.topics_eval`.

| | F1 macro | Acierto | Sin tema |
|---|---|---|---|
| Reglas sobre etiquetas de GDELT | 0,514 | 47 % | 73 |
| Modelo propio (solo título) | 0,564 | 54 % | 66 |
| **Combinado (publicado)** | **0,587** | **60 %** | 25 |

- **Diferencia con las reglas** (intervalo de confianza al 95 %, por bootstrap):
  - modelo: [−0,03; +0,13], no concluyente con 300 titulares;
  - combinado: [+0,005; +0,14], mejora real aunque pequeña.
- **Dónde gana el modelo:** en cultura y deporte, donde las reglas fallan mucho (F1 0,70 frente a 0,32), y en tecnología.
- **Dónde gana GDELT:** en conflicto. Las reglas tienen buenas etiquetas de guerra y terrorismo, y el modelo las confunde con política.
- **Idiomas:** no funciona peor fuera del inglés y el español (F1 0,61 frente a 0,56).
- **Errores frecuentes:** sociedad ↔ salud y conflicto; cultura sin tema; clima, con solo 12 ejemplos, es el tema más débil.

**Respuesta a la pregunta de §5 del diseño v3:** el modelo no se limita a imitar a GDELT. Aprende de otra fuente, las secciones de los medios, y lee lo mismo que el usuario, el título. Por eso corrige los fallos de GDELT en cultura, deporte y tecnología. Las reglas siguen aportando donde GDELT es fuerte (conflicto) y cuando el modelo duda.

## 4. Decisiones técnicas

- **Sin scikit-learn en producción.** `scripts/topics_train.py` exporta el vocabulario, el idf y los pesos a `data/topics/model.json.gz` (1,8 MB). `app/topics.Model` repite el cálculo en Python puro. Una prueba comprueba que da las mismas probabilidades que scikit-learn. Así se evitan unos 100 MB más en la imagen y los problemas de cargar con pickle un modelo entre versiones distintas de Python.
- **Velocidad:** 1 ms por título. Cada tanda de 15 minutos se clasifica fuera del bucle de eventos (`asyncio.to_thread`).
- **Almacenamiento:**
  - cada noticia guarda su tema (`articles.topic`);
  - se cuentan las noticias por país y tema en cada tanda (tabla `topic_counts`, 7 días como el resto).
- **API:**
  - `/api/heatmap?topic=` (sin uso en la web desde que se quitó la barra del globo);
  - `/api/country/{slug}/topics`;
  - `/api/country/{slug}/news?topic=`;
  - un tema desconocido devuelve 422.
- **Web:**
  - el filtro de temas está solo en las noticias del país abierto;
  - cada noticia lleva su etiqueta;
  - una nota avisa de que el clasificador puede equivocarse.
- **Datos fuera del repositorio:** los titulares de entrenamiento (`backend/topics_data/`, unos 280 MB). Se pueden regenerar con `scripts/topics_dataset.py`. En el repositorio sí están el modelo y el conjunto de evaluación.

## 5. Reentrenar

```
cd backend
python -m scripts.topics_dataset topics_data --days 14
python -m scripts.topics_train topics_data
python -m scripts.topics_eval
```

## 6. Pendiente

- Que Andrés revise unos 50 titulares del conjunto de evaluación para medir el acuerdo con las etiquetas de Claude.
- Más ejemplos de clima y salud: son los temas con menos datos.
