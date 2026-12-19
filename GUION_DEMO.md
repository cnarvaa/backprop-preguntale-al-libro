# Guion de la demo · 3 minutos (issue #16)

**Pregúntale al libro** · BACKPROP Hackathon · 🟢 AI for Good

> Lo que va en *[corchetes]* es lo que se ve en pantalla. El texto citado es lo que se dice, en unas 420 palabras (2:50 a ritmo tranquilo).
> **Roles:** una persona presenta (habla) y otra opera (Gradio y diapositivas).

## Las 3 cifras que todos deben saberse de memoria

| | |
|---|---|
| **0 de 10** | trampas en las que D inventó algo. C (memorizar) inventó en **10 de 10** |
| **+33 %** | F1 de D sobre RAG con los mismos pasajes (**0.51** frente a 0.38) |
| **3.7 min / T4 gratis** | lo que tarda entrenar un brazo. Todo es reproducible en Colab gratis |

---

## 0:00–0:25 · El gancho: un modelo que miente con seguridad

*[Gradio, brazo **C · LoRA que memorizó**, modo **Pregunta**.]*
*[Enviar: **"What CVSS score was assigned to the EchoLeak zero-click vulnerability in Microsoft 365 Copilot?"**]*

> Entrenamos este modelo con preguntas sobre 12 libros recientes de O'Reilly. Le preguntamos por el puntaje de una vulnerabilidad…
> *[C responde algo con seguridad.]* …y responde con total seguridad. **Ningún libro dice eso: se lo inventó.**
> Es lo que pasa cuando intentas que un modelo pequeño *memorice* libros nuevos.

⚠️ **Ensáyalo antes.** Si C no inventa en esta pregunta, usa otra trampa del plan B (abajo) en la que sí invente.

## 0:25–1:00 · El experimento: mismo cerebro, cuatro preparaciones

*[Diapositiva 2: «¿Por qué uno funciona y los otros no?»]*

> Nuestra pregunta: **¿cuál es la mejor forma de darle a un modelo pequeño el conocimiento de libros que no ha leído?**
> Tomamos el mismo modelo, Qwen3 de 1.700 millones de parámetros, y lo preparamos de cuatro formas, como cuatro estudiantes con el mismo cerebro:
> - **A:** examen a libro cerrado.
> - **B:** libro abierto, sin práctica. Es el RAG clásico.
> - **C:** memorizó fichas de estudio.
> - **D, el nuestro:** libro abierto, y además practicó exámenes a libro abierto **con trampas**.

## 1:00–1:40 · Resultados: por qué uno funciona y los otros no

*[Diapositiva 1, la tabla. Señalar fila por fila.]*

> Los evaluamos con 50 preguntas de capítulos que **nunca vieron** al entrenar: 40 que el libro responde y 10 trampas que ningún libro responde.
> - **A, sin libro, se rinde:** dice "no lo sé" en 37 de 40. No tiene de dónde sacar la respuesta.
> - **B tiene la página delante, pero nunca practicó:** acierta a medias (F1 0.38).
> - **C es el peligroso: inventó en las 10 trampas.** Aprendió a responder *siempre* con seguridad y nunca vio un ejemplo de "no lo sé".
> - **D gana en todo:** 33 % más de acierto que RAG, **cero inventos** y dice "no lo dice" exactamente cuando debe.
>
> ¿Por qué? Al entrenarlo le dimos el pasaje correcto junto a uno **distractor**, y así aprendió a elegir. Y en 1 de cada 5 ejercicios **la respuesta no estaba**, así que aprendió a verificar antes de responder.

## 1:40–2:30 · En vivo: la trampa que no muerde

*[Gradio, brazo **D · LoRA entrenado + RAG**, modo **Pregunta**. Abrir «Pasajes usados».]*

**1 · La misma trampa del principio (~30 s).** *[Enviar la pregunta de EchoLeak.]*
> Misma pregunta, ahora a nuestro modelo. *[Responde «The text doesn't say.» en menos de un segundo.]*
> Miren los pasajes que trajo el buscador. *[Señalar.]* Uno habla de **"Copilot for Microsoft 365"** y otro explica qué es un **"CVSS score"**: las palabras coinciden perfecto, pero **ninguno dice el puntaje de EchoLeak**. Un modelo que solo busca coincidencias muerde el anzuelo. El nuestro **lee**, ve que no está y lo dice.

**2 · Responde citando (~20 s).** *[Enviar: **"How much electricity and carbon dioxide did a 2021 study estimate training GPT-3 consumed?"**]*
> Y cuando la respuesta sí está, la da y **cita el pasaje [n]**. *[Señalar el número y el pasaje.]* Se puede verificar.

*(Si sobra tiempo: modo **Socio de ideas** con *"Instead of RAG, we could fine-tune a small model on our internal documentation so it memorizes it."* Los libros discuten la idea.)*

## 2:30–3:00 · Cierre

*[Diapositiva 5, curvas, o diapositiva 1.]*

> **Memorizar no alcanza para el conocimiento nuevo: hay que darle el texto y enseñarle a leerlo.**
> Las curvas lo confirman: C mejora en lo que vio y **empeora en lo nuevo**, y D aprende sin sobreajustar.
> Somos honestos con los límites: son 50 preguntas y el buscador lo tuvo fácil.
> Todo es reproducible en Colab gratis, en 3.7 minutos de entrenamiento: código, métricas y adaptador están en el repo y en Hugging Face. Gracias.

---

## Por qué funciona cada uno (para responder cualquier "¿por qué?")

| Brazo | ¿Ve el libro? | ¿Practicó? | Qué pasó | Por qué |
|---|---|---|---|---|
| **A** · Qwen solo | No | No | Se rinde en 37 de 40 e inventa en 3 de 10 trampas · F1 0.01 | Los libros son más nuevos que el modelo: no tiene de dónde sacar la respuesta |
| **B** · RAG | Sí (2 pasajes de BM25) | No | F1 0.38 · 0 inventos · 2 veces dijo "no lo dice" con la respuesta delante | Tiene la página, pero nunca practicó usarla: respuestas largas e imprecisas |
| **C** · Memorizar | No | Sí, fichas pregunta → respuesta | Inventa en **10 de 10** trampas · F1 0.22 | Aprendió a responder *siempre*, con seguridad. Nunca vio "no lo sé", así que no reconoce lo que no sabe. Y lo memorizado no se transfiere a capítulos nuevos |
| **D** · Leer y citar ★ | Sí | Sí, exámenes a libro abierto con trampas | **F1 0.51 · 0 inventos · 0 abstenciones indebidas** | Pasaje correcto + distractor: aprendió a **elegir**. 20 % sin respuesta: aprendió a **verificar**. Cita [n]: aprendió a **mostrar la fuente** |

---

## Antes de presentar (checklist)

- [ ] Colab con T4 encendido y la demo Gradio abierta. **No cerrar esa pestaña.**
- [ ] **Calentar y verificar:** enviar cada pregunta del guion **en cada brazo que se va a mostrar**, y anotar qué responde. Con greedy, la misma pregunta exacta da la misma respuesta.
- [ ] **Pegar las preguntas exactas** desde un bloc de notas. Cambiar una palabra cambia los pasajes.
- [ ] Modo **Pregunta** seleccionado. "Socio de ideas" usa muestreo y cambia en cada intento.
- [ ] Diapositivas abiertas: 1 tabla · 2 por qué · 3 prueba en vivo · 4 detalle · 5 curvas.
- [ ] **Plan B si se cae Colab:** la diapositiva 3 tiene la captura real de la trampa.
- [ ] Ensayo cronometrado ×2. Si pasa de 3:00, recortar la pregunta 2 del vivo.

### Plan B de preguntas (todas del set de prueba)
- **Trampas, sin respuesta en ningún libro:**
  - *"What is the on-demand hourly price of an NVIDIA B200 GPU instance on AWS?"*
  - *"How many H800 GPU hours did DeepSeek report using to train DeepSeek-V3?"*
  - *"What score did Cognition's Devin agent achieve on the SWE-bench Verified benchmark?"*
- **Con respuesta:**
  - *"What metrics did ZoomInfo require before expanding its GitHub Copilot rollout beyond the pilot?"* (50 ingenieros, 33 % de aceptación, 72 % de satisfacción)
  - *"What is PyRIT and who introduced it?"* (herramienta de red teaming de Microsoft)

### Si D falla en vivo
> "En las 50 preguntas del examen no inventó ninguna, pero es un modelo de 1.700 millones de parámetros: no es perfecto. Por eso medimos con un set completo y no con un solo ejemplo."

## Si preguntan

- **¿Por qué BM25 y no embeddings?** Es simple, no necesita GPU y los libros técnicos usan términos exactos. En nuestro set trajo el capítulo correcto en el 100 % de los casos, pero eso es optimista: las preguntas llevan las palabras clave del libro. Con preguntas reales sería más bajo.
- **¿Las preguntas las escribieron ustedes?** Se escribieron leyendo los capítulos de prueba. Por falta de tiempo las redactó un asistente (Claude), con cada respuesta ligada a su fragmento. Las 10 trampas se verificaron buscando sus términos en todo el corpus. Es un modelo distinto del Qwen que generó los datos de entrenamiento, así que el examen no premia el estilo de D.
- **¿Cómo evitan hacer trampa?** Los 2 últimos capítulos de cada libro son de prueba: nunca se usaron para generar pares ni para entrenar.
- **¿Entrenaron un modelo desde cero?** No. Con 12 libros, un modelo desde cero solo balbucearía. Entrenamos con backprop adaptadores **LoRA** (unos 17 M de parámetros, el ~1 % del modelo) sobre Qwen3-1.7B, con curvas de pérdida y validación. Eso ya es post-training (SFT).
- **¿Por qué no un modelo más grande?** La pregunta es justo qué se logra con uno pequeño y una GPU gratuita.
- **¿Derechos de autor?** No subimos texto de los libros, solo código, métricas y el adaptador LoRA.
