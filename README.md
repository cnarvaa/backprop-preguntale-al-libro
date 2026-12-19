# Pregúntale al libro 📚

**BACKPROP Hackathon · 🟢 AI for Good**

¿Cuál es la mejor forma de darle a un LLM pequeño el conocimiento de **libros recientes** que no conoce?
Comparamos tres (o cuatro) estrategias sobre las mismas preguntas de prueba y entrenamos un asistente que responde **citando el libro** y dice **"El texto no lo dice."** cuando no hay respuesta.

| Brazo | Qué es | ¿Entrena? |
|---|---|---|
| A | Qwen3-1.7B solo, sin libros | No |
| B | RAG: BM25 trae 2 pasajes y se pegan en el prompt | No |
| **D** | **LoRA entrenado para responder con pasajes (correcto + distractor + "no lo dice")** | **Sí** |
| C (opcional) | LoRA con pregunta → respuesta, sin pasaje (memorizar) | Sí |

➡️ **Contrato de datos, prompts por persona y horario:** [`PLAN_EQUIPO.md`](PLAN_EQUIPO.md)

## Estructura

```
notebooks/
  01_datos.ipynb            Persona 1 · EPUB → fragmentos → pares pregunta/respuesta
  02_entrenar.ipynb         Persona 2 · LoRA (Unsloth) brazo D + socio de ideas
  02c_memorizar.ipynb       Persona 1 · brazo C (opcional): LoRA pregunta → respuesta sin pasajes
  03_evaluar_y_demo.ipynb   Persona 3 · métricas A/B/C/D + demo Gradio
resultados/                 curvas.png, curvas_C.png, tabla.png, metricas.json (sí se suben)
```

Los libros, los fragmentos, los pares y los checkpoints viven en Google Drive (`MyDrive/backprop/`), **no en el repo**.

## Cómo trabajamos (3 horas, sin conflictos)

1. **Cada persona edita solo su notebook.** Los notebooks se mezclan muy mal en git: nunca editen el de otro.
2. Desde Colab: **Archivo → Guardar una copia en GitHub** → este repo, rama `main`, ruta `notebooks/<su notebook>.ipynb`.
3. Desde la terminal: `git pull` antes de `git push`.
4. Cada tarea es un **issue**. Al terminar, ciérrenlo o escriban `Cierra #N` en el mensaje del commit.
5. ¿Bloqueado? Etiqueta `bloqueante` en el issue y avisen por el chat.
6. **Nunca suban texto de los libros** (EPUB, PDF, fragmentos, pares): están en `.gitignore`.

## Reproducir

Todo corre en **Google Colab con GPU T4 gratuita**. No hace falta ninguna clave de API.

### Qué necesitas
- Una cuenta de Google con unos 2 GB libres en Drive.
- **Tus propios EPUB** de los libros. No se distribuyen aquí porque tienen derechos de autor. Usamos 12 libros técnicos recientes de O'Reilly en inglés; cualquier conjunto de EPUB sirve, aunque las cifras cambiarán.
- En cada notebook: *Entorno de ejecución → Cambiar tipo de entorno → **T4 GPU***.

### 0 · Preparar Drive
Crea en *Mi unidad* esta carpeta y copia ahí los EPUB, sueltos o en un `.zip`:
```
MyDrive/backprop/libros/
```
Todos los notebooks montan Drive y leen y escriben en `MyDrive/backprop/`.

### 1 · Datos: `notebooks/01_datos.ipynb` (~20 min)
Dale **Run all**.
1. Extrae el texto de los EPUB, sin índices, copyright ni agradecimientos, y lo corta en fragmentos de unas 250 palabras.
2. Lo divide **por capítulo**: los 2 últimos capítulos de cada libro son `test`, el anterior es `val` y el resto es `train`.
3. Con **Qwen3-4B-Instruct-2507** en 4 bits genera pares pregunta → respuesta, solo de `train` y `val`.
4. Filtra los pares cuya respuesta no se apoya en el fragmento.

Guarda de forma incremental: si Colab se cae, vuelve a darle Run all y sigue donde iba.

- Sale: `datos/fragmentos.jsonl`, `datos/pares.jsonl` y `datos/capitulos_test.txt`.
- Con `MAX_FRAGMENTOS = 600` nos dio 3 947 fragmentos y **1 292 pares** (1 169 train · 123 val), con un ~18 % descartado por el filtro.

### 2 · Preguntas de prueba (~40 min a mano)
Escribe `datos/prueba_manual.jsonl` con unas 50 preguntas **en inglés**, sacadas de los capítulos listados en `capitulos_test.txt`:
- unas 40 que el libro sí responde;
- unas 10 del mismo tema que el libro **no** responde (`"responde_el_libro": false`).

Formato en [`PLAN_EQUIPO.md`](PLAN_EQUIPO.md).

> En nuestra corrida, el PC de Persona 3 falló y las 50 preguntas las escribió un asistente (Claude) leyendo fragmentos de los capítulos `test`. Cada pregunta con respuesta apunta a su `fragmento_id`. Para las 10 sin respuesta se verificó que sus términos clave no aparecen en ningún fragmento. Al ser un modelo distinto del Qwen3-4B que generó los pares de entrenamiento, el examen no premia el "estilo" de los datos de D.

### 3 · Entrenar el brazo D: `notebooks/02_entrenar.ipynb` (~35–45 min)
Entrena LoRA r=16 sobre `unsloth/Qwen3-1.7B-unsloth-bnb-4bit` con Unsloth + TRL `SFTTrainer`. Cada ejemplo trae el pasaje correcto, un distractor de otro capítulo y una respuesta citada `"According to the text, … [k]"`. En el 20 % de los casos solo hay distractores y la respuesta es `"The text doesn't say."`. Se guarda el mejor checkpoint según la pérdida de validación.
- La **sección 3** extrae los scripts `p2_0*.py` a `MyDrive/backprop/codigo_p2/`. Hay que correrla.
- La **sección 4** descarga `pares.jsonl` con la API de Drive (`DATOS_ID`) y apunta a nuestra carpeta: **sáltala**. Si `pares.jsonl` está en `MyDrive/backprop/datos/`, los scripts lo leen de ahí.
- Por defecto son 2 épocas (unos 292 pasos, lote efectivo 8, lr 2e-4).
- `MINUTOS_DISPONIBLES` y `EPOCAS` (en `p2_02_preparar.py`) controlan la duración.
- Las secciones 8 y 9 hacen una prueba rápida B vs D y la demo del «socio de ideas». La sección 10 sube el adaptador a Hugging Face.
- Sale: `modelos/brazo_D/` (adaptador + `entrenamiento.json`), `resultados/curvas.png`, `resultados/prueba_rapida_BvsD.json` y logs de Kelvin en `runs/`.

### 4 · (Opcional) Brazo C: `notebooks/02c_memorizar.ipynb` (~15 min)
Dale **Run all**. Entrena el mismo LoRA, pero con pregunta → respuesta **sin pasajes** (memorizar), durante 3 épocas. Mide la pérdida y el F1 en pares vistos contra no vistos.
- Sale: `modelos/brazo_C/`, `resultados/curvas_C.png` y `resultados/memorizacion_C.json`.

### 5 · Evaluar y demo: `notebooks/03_evaluar_y_demo.ipynb` (~20 min)
1. Construye BM25 sobre **todos** los fragmentos.
2. Genera respuestas greedy de cada brazo a las preguntas de `prueba_manual.jsonl`:
   - **A:** Qwen solo.
   - **B:** Qwen + top-2 BM25.
   - **C:** si existe `modelos/brazo_C/`.
   - **D:** adaptador + top-2 BM25.
3. Calcula F1 de tokens, abstención, tasa de alucinación, Recall@2 del buscador y segundos por respuesta.

A y B se pueden correr antes de que exista D. Cuando D esté listo, vuelve a correr desde la sección 4.

- Sale: `resultados/predicciones_<brazo>.jsonl`, `resultados/metricas.json`, `resultados/tabla.png` y la demo Gradio (enlace `share=True`).

### Qué se sube al repo
Solo código, `resultados/metricas.json`, `tabla.png`, `curvas*.png` y el enlace a los pesos (adaptador LoRA). **Nunca** los EPUB, los fragmentos, los pares ni las predicciones, porque contienen texto de los libros.

## Resultados

**50 preguntas de prueba** de los capítulos `test` (nunca vistos al entrenar): 40 que el libro responde y 10 que no. Mismo modelo base (Qwen3-1.7B en 4 bits), generación greedy, BM25 top-2. Datos en [`resultados/metricas.json`](resultados/metricas.json).

![Resultados A/B/C/D](resultados/tabla.png)

| Brazo | F1 ↑ | Abstención: precisión ↑ | Abstención: cobertura ↑ | Alucinación ↓ | Abstención indebida ↓ | Recall@2 | s/resp. |
|---|---|---|---|---|---|---|---|
| A · Qwen solo | 0.01 | 0.16 | 0.70 | 0.30 | 0.93 | — | 0.18 |
| B · RAG (BM25, sin entrenar) | 0.38 | 0.83 | **1.00** | **0.00** | 0.05 | 1.00 | 0.49 |
| C · LoRA que memoriza (sin pasajes) | 0.22 | — | 0.00 | 1.00 | **0.00** | — | 0.17 |
| **D · LoRA que lee y cita (RAFT)** | **0.51** | **1.00** | **1.00** | **0.00** | **0.00** | 1.00 | 0.35 |

- **Alucinación:** en las 10 preguntas que el libro no responde, cuántas veces respondió algo en vez de decir "The text doesn't say."
- **Abstención indebida:** en las 40 que sí tienen respuesta, cuántas veces dijo "The text doesn't say."

### Qué aprendimos
- **D es el mejor en todo.** Supera a B en F1 (0.51 frente a 0.38, +33 %) con los mismos pasajes, se abstiene exactamente cuando debe, no alucina y responde más rápido que B porque sus respuestas son más cortas. Entrenar a *leer* sí aporta sobre RAG sin entrenar.
- **Memorizar (C) no sirve para conocimiento nuevo.** Responde siempre, incluso a las 10 preguntas sin respuesta (alucinación 1.00), y su F1 es bajo en capítulos no vistos. En su propio notebook: F1 0.46 en pares vistos frente a 0.33 en no vistos, con pérdida 1.41 frente a 2.34 ([issue #5](https://github.com/cnarvaa/backprop-preguntale-al-libro/issues/5)).
- **Qwen solo (A) casi siempre dice "no lo sé"** (93 % de abstención indebida), y cuando responde a lo que no está en el libro, inventa (30 %).

### Limitaciones (honestas)
- Son **solo 50 preguntas** (10 negativas): las diferencias pequeñas no son significativas.
- **Recall@2 = 1.00 es optimista.** Las preguntas se escribieron con los términos clave del fragmento, así que BM25 lo encuentra siempre. Con preguntas de usuarios reales el buscador fallará más, y B y D bajarán.
- El F1 de tokens castiga paráfrasis correctas: es una métrica estricta.

### Curvas de pérdida y validación

| Brazo D (lee y cita) | Brazo C (memoriza) |
|---|---|
| ![curvas D](resultados/curvas.png) | ![curvas C](resultados/curvas_C.png) |
| 292 pasos (2 épocas, 1 163 ejemplos). La pérdida de validación baja de 5.15 a ~0.46 y se queda ahí: aprendió el formato y la tarea sin sobreajustar. Se guardó el mejor checkpoint por `eval_loss`. | 3 épocas. La pérdida en pares **vistos** sigue bajando (6.19 → 1.41), pero en pares **no vistos** se estanca y luego **sube** (mínimo ~2.2 → 2.34): memoriza sin generalizar. |

### Pesos
Adaptador LoRA del brazo D en Hugging Face: *enlace pendiente* ([issue #9](https://github.com/cnarvaa/backprop-preguntale-al-libro/issues/9)).
