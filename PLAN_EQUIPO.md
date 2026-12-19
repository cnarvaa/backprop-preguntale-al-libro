# BACKPROP · "Pregúntale al libro" — plan del equipo (3 h)

**Pregunta del proyecto:** ¿cuál es la mejor forma de darle a un LLM pequeño el conocimiento de libros recientes que no conoce?

**Reparto:** Persona 1 · Datos = @cnarvaa (tiene los libros) · Persona 2 · Entrenamiento = @LuxWise · Persona 3 · Evaluación y demo = @contjdiaz

**Libros:** 12 EPUB de O'Reilly en inglés (LLMs, agentes, LangChain, LLMOps, seguridad, estrategia). **Todo el texto de datos va en inglés.** Persona 1 ya tiene su notebook listo: [`notebooks/01_datos.ipynb`](https://colab.research.google.com/github/cnarvaa/backprop-preguntale-al-libro/blob/main/notebooks/01_datos.ipynb). Los capítulos de prueba salen en `datos/capitulos_test.txt`.

| Brazo | Qué es | ¿Entrena? |
|---|---|---|
| A | Qwen solo, sin libros | No |
| B | RAG: BM25 trae 2 pasajes y se los pega en el prompt | No |
| D | LoRA entrenado para responder con pasajes (correcto + distractor + "no lo dice") | **Sí** |
| C (opcional) | LoRA con pregunta → respuesta sin pasaje (memorizar) | Sí |

---

## 1. CONTRATO COMÚN (todos usan exactamente esto)

### Carpeta compartida en Google Drive: `MyDrive/backprop/`

```
backprop/
  libros/                      ← los EPUB (PDF solo si no hay EPUB)
  datos/
    fragmentos.jsonl           ← Persona 1
    pares.jsonl                ← Persona 1
    prueba_manual.jsonl        ← Persona 3
  modelos/brazo_D/             ← Persona 2 (adaptador LoRA)
  runs/                        ← logs de Kelvin
  resultados/
    predicciones_A.jsonl, predicciones_B.jsonl, predicciones_D.jsonl
    metricas.json, tabla.png, curvas.png
```

### Formatos (una línea JSON por registro)

`fragmentos.jsonl`
```json
{"id": "L1-0042", "libro": "Título", "capitulo": 7, "orden": 42, "texto": "...~250 palabras...", "split": "train"}
```
- `split` ∈ `train` | `val` | `test`. **Se divide por capítulo:** los **2 últimos capítulos de cada libro = `test`**, el capítulo anterior = `val`, el resto = `train`.

`pares.jsonl` (solo de fragmentos `train` y `val`)
```json
{"fragmento_id": "L1-0042", "pregunta": "¿...?", "respuesta": "1–2 frases fieles al fragmento.", "split": "train"}
```

`prueba_manual.jsonl` (escritas a mano, de capítulos `test`)
```json
{"pregunta": "¿...?", "respuesta": "...", "libro": "Título", "capitulo": 12, "responde_el_libro": true}
```
- ~40 con `responde_el_libro: true` y ~10 con `false` (preguntas del tema que los libros NO responden). **En inglés.**

`predicciones_<brazo>.jsonl`
```json
{"pregunta": "...", "referencia": "...", "responde_el_libro": true, "pasajes_ids": ["L1-0042", "L1-0007"], "prediccion": "..."}
```

### Constantes (copiar igual en todos los notebooks)

```python
MODELO = "unsloth/Qwen3-1.7B-unsloth-bnb-4bit"   # instruct, 4 bits. Si no carga: "unsloth/Qwen3-1.7B" con load_in_4bit=True
MAX_LONGITUD = 1024
N_PASAJES = 2
P_NEGATIVOS = 0.2
IDIOMA = "en"                       # los libros son de O'Reilly, en inglés: pares, preguntas y respuestas en inglés
NO_SABE = "The text doesn't say."

SYSTEM_RAG = ("Answer the question using only the passages. Cite the passage you used with [n]. "
              f"If the passages do not contain the answer, reply exactly: {NO_SABE}")
SYSTEM_SOLO = f"Answer the question in 1 or 2 sentences. If you don't know, reply exactly: {NO_SABE}"

def armar_mensajes(pregunta, pasajes=None):
    """pasajes: lista de textos (o None para el brazo A). Devuelve la lista de mensajes del chat."""
    if pasajes is None:
        return [{"role": "system", "content": SYSTEM_SOLO},
                {"role": "user", "content": f"Question: {pregunta}"}]
    bloque = "\n\n".join(f"[{i + 1}] {p}" for i, p in enumerate(pasajes))
    return [{"role": "system", "content": SYSTEM_RAG},
            {"role": "user", "content": f"Passages:\n{bloque}\n\nQuestion: {pregunta}"}]

def armar_prompt(tok, pregunta, pasajes=None):
    return tok.apply_chat_template(armar_mensajes(pregunta, pasajes), tokenize=False,
                                   add_generation_prompt=True, enable_thinking=False)
```
Respuesta objetivo del brazo D: `"According to the text, ... [2]"` + `tok.eos_token`, o exactamente `NO_SABE` + `tok.eos_token`.

### Reglas
1. **A la hora 1:15 debe existir una corrida completa**, aunque sea chica.
2. **Ningún entrenamiento se lanza después de las 2:00.**
3. **Nada de los capítulos `test` se usa para generar pares ni para entrenar.**
4. Si los libros tienen derechos de autor: **no subir texto ni fragmentos al repo**, solo código, métricas y pesos del brazo D.

---

## 2. PROMPTS PARA PEGAR EN CADA ASISTENTE DE CÓDIGO
Cada persona pega su bloque **junto con la sección 1 (contrato)**.

### 👤 Persona 1 · Datos

> Escribe un notebook de Google Colab en español (`01_datos.ipynb`) que:
> 1. Monte Google Drive y lea todos los EPUB de `MyDrive/backprop/libros/` (si un libro solo está en PDF, usar PyMuPDF).
> 2. Extraiga el texto en orden de lectura (spine del EPUB): `zipfile` + BeautifulSoup, solo etiquetas `<p>` y `<h1>`–`<h6>`, descartando portada, índice, créditos y secciones con menos de 80 palabras. Cada documento del spine con un título cuenta como un capítulo.
> 3. Corte cada capítulo en fragmentos de ~250 palabras respetando párrafos, y asigne `split` por capítulo según el contrato (2 últimos capítulos de cada libro = test, el anterior = val, resto = train). Guarde `datos/fragmentos.jsonl` e imprima cuántos fragmentos hay por libro y split.
> 4. Genere 3 pares pregunta → respuesta por fragmento `train`/`val` con un LLM: [OPCIÓN A: la API que tengamos, en lotes en paralelo] / [OPCIÓN B: `Qwen3-4B-Instruct-2507` en 4 bits con Unsloth, generación en lotes de 16 con padding a la izquierda]. Prompt: preguntas variadas (quién, qué, por qué, cómo) que se respondan SOLO con el fragmento; respuestas de 1–2 frases; salida en JSON. Parseo robusto: ignorar las que no sean JSON válido.
> 5. Filtre: descartar preguntas de menos de 4 palabras, duplicadas, o cuya respuesta comparta menos del 40 % de sus palabras de contenido (≥4 letras) con el fragmento.
> 6. Guarde **de forma incremental** en `datos/pares.jsonl` (si se cae Colab, que retome donde iba). **Entregue un primer lote de ~300 pares cuanto antes** y luego complete ~1 500.
> 7. Muestre 5 pares al azar para revisarlos a ojo.

### 👤 Persona 2 · Entrenamiento (el más difícil → el asistente premium)

> Partiendo del notebook 04 de Unsloth (https://github.com/Robert-Gomez-AI/hackaton-notebooks/blob/main/04_finetuning_unsloth.ipynb), escribe `02_entrenar.ipynb` en español para Colab T4 que:
> 1. Cargue `MODELO` del contrato con `FastLanguageModel` (4 bits) y añada LoRA r=16 como en el 04.
> 2. Lea `pares.jsonl` y `fragmentos.jsonl` y construya ejemplos prompt/completion con `armar_prompt` del contrato: con probabilidad `1 − P_NEGATIVOS`, los pasajes son el correcto + 1 distractor de **otro capítulo** en orden aleatorio, y la respuesta es `"According to the text, <respuesta> [k]"`. Con probabilidad `P_NEGATIVOS`, los dos son distractores y la respuesta es `NO_SABE`. Completion + `tok.eos_token`. Descartar ejemplos de más de `MAX_LONGITUD` tokens.
> 3. Entrene con `SFTTrainer` + `KelvinCallback` como en el 04, con `eval_strategy="steps"`, `eval_steps=25`, `save_strategy="steps"`, `save_steps=25`, `load_best_model_at_end=True`, `metric_for_best_model="eval_loss"`, `save_total_limit=2`, `output_dir` en Drive. `max_steps` configurable; antes, medir el tiempo de 10 pasos e imprimir el estimado total.
> 4. Mida `trainer.evaluate()` ANTES de entrenar (línea base) y después.
> 5. Guarde el adaptador en `modelos/brazo_D/` y las curvas de pérdida de entrenamiento y validación en `resultados/curvas.png`.
> 6. Celda opcional: brazo C = mismos pares, pero `armar_prompt(tok, pregunta, None)` y la respuesta sola (sin pasajes ni negativos).
> 7. Celda de "socio de ideas": el usuario escribe una idea, BM25 trae 3 pasajes y el modelo responde con la estructura *Qué dicen los libros [n] · Qué la apoya · Qué falta o la contradice · Siguiente paso*.

### 👤 Persona 3 · Evaluación y demo

> Escribe `03_evaluar_y_demo.ipynb` en español para Colab T4 que:
> 1. Construya un buscador BM25 (`rank_bm25`) sobre **todos** los fragmentos de `fragmentos.jsonl` (minúsculas, sin tildes, sin stopwords en inglés).
> 2. Para cada pregunta de `prueba_manual.jsonl` genere respuestas de: **A** (`armar_prompt(tok, pregunta, None)`), **B** (modelo sin entrenar + top-2 BM25) y **D** (mismo modelo + adaptador `modelos/brazo_D/` + top-2 BM25). Generación greedy, `max_new_tokens=120`, en lotes con padding a la izquierda. Guarde `predicciones_<brazo>.jsonl`.
> 3. Calcule por brazo: **F1 de tokens** contra la referencia (estilo SQuAD, normalizando minúsculas, tildes, puntuación y quitando las citas [n]) en las preguntas que el libro sí responde; **abstención**: precisión y cobertura de `NO_SABE` (acierto = decir NO_SABE cuando `responde_el_libro` es false); **tasa de alucinación** = responde algo distinto de NO_SABE cuando el libro no lo responde; **Recall@2 del buscador** (¿el capítulo correcto aparece en los 2 pasajes?); segundos por respuesta.
> 4. Guarde `metricas.json` y una tabla/gráfica `tabla.png` comparando A, B y D (y C si existe).
> 5. Haga una demo en Gradio (`share=True`) con una caja de pregunta, un selector de brazo (A/B/D) y otro de modo (pregunta / socio de ideas), que muestre la respuesta y los pasajes usados.
>
> Mientras Persona 2 entrena: correr A y B ya (no necesitan entrenamiento).

---

## 3. HORARIO

| Hora | Persona 1 · Datos | Persona 2 · Entrenamiento | Persona 3 · Evaluación y demo |
|---|---|---|---|
| 0:00–0:15 | Subir libros a Drive, extraer texto | Notebook 04 abierto, GPU lista | **Escribir preguntas de prueba a mano** de los 2 últimos capítulos |
| 0:15–0:45 | Fragmentos + primeros 300 pares | Adaptar 04 (prompt arriba); probar con pares falsos | Seguir preguntas (meta: 50) + script de evaluación |
| 0:45–1:15 | Completar ~1 500 pares | **Corrida corta completa** con 300 pares | Correr A y B |
| 1:15–2:00 | Brazo C o experimento con % de negativos (si hay cuenta libre) | **Corrida final de D** | Demo Gradio + README |
| 2:00–2:20 | Gráficas | Subir pesos a Hugging Face | **Evaluar D** → tabla final |
| 2:20–2:40 | README: cómo reproducir | Modo socio de ideas | Guion de la demo |
| 2:40–3:00 | **Congelar y ensayar la demo 2 veces** | | |

## 4. DEMO DE 3 MINUTOS
1. **Problema (30 s):** "Libros recientes; el modelo no los conoce" → brazo A fallando.
2. **Resultados (60 s):** tabla A/B/D + curvas de pérdida y validación.
3. **En vivo (60 s):** una pregunta con cita, una que responde "El texto no lo dice", una idea al socio.
4. **Aprendizaje (30 s):** "Memorizar no basta: hay que enseñarle a leer."

## 5. ENTREGABLES
- [ ] Repo con los 3 notebooks + README (cómo reproducir, semilla, versiones)
- [ ] `curvas.png` (pérdida de entrenamiento y validación) y `tabla.png` / `metricas.json`
- [ ] Adaptador del brazo D en Hugging Face (o en el repo)
- [ ] Demo de 3 minutos ensayada
