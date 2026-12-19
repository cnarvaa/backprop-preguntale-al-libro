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
  02_entrenar.ipynb         Persona 2 · LoRA (Unsloth) brazo D (+ C opcional)
  03_evaluar_y_demo.ipynb   Persona 3 · métricas A/B/D + demo Gradio
resultados/                 curvas.png, tabla.png, metricas.json (sí se suben)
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

> Se completa al final (issue de README).

1. Copiar los EPUB a `MyDrive/backprop/libros/`.
2. `notebooks/01_datos.ipynb` → genera `datos/fragmentos.jsonl` y `datos/pares.jsonl`.
3. `notebooks/02_entrenar.ipynb` (Colab T4) → `modelos/brazo_D/`.
4. `notebooks/03_evaluar_y_demo.ipynb` → `resultados/` y demo.

## Resultados

> Se completa al final: tabla A/B/D, curvas de pérdida/validación y enlace a los pesos.
