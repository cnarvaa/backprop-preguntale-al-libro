# Guion de la demo · 3 minutos (issue #16)

**Pregúntale al libro** · BACKPROP Hackathon · 🟢 AI for Good

> Los huecos `⟨…⟩` se rellenan con `resultados/metricas.json` cuando esté evaluado D.
> Texto hablado: ~420 palabras, unos 2:50 a ritmo tranquilo. Lo que va entre *[corchetes]* es lo que se ve en pantalla.

**Roles:** quien presenta (habla) · quien opera la demo (Gradio + pestañas). Pueden ser la misma persona.

---

## 0:00–0:30 · El problema

*[Pantalla: demo Gradio, brazo **A · Qwen solo**. Pregunta ya escrita.]*

> Los modelos de lenguaje no conocen los libros que salieron después de su entrenamiento. Y los modelos pequeños, los que caben en una GPU gratuita, menos aún.
>
> Le preguntamos a Qwen3, de 1.700 millones de parámetros, algo que viene en uno de nuestros 12 libros de O'Reilly:

*[Enviar: **"Which benchmark can be used to evaluate defenses against prompt injection?"**]*

> ⟨Si inventa:⟩ Responde con seguridad… y se lo inventa. El libro dice *Lakera PINT Benchmark*.
> ⟨Si dice "The text doesn't say.":⟩ Por lo menos es honesto: no lo sabe. El libro dice *Lakera PINT Benchmark*.
>
> Nuestra pregunta: **¿cuál es la mejor forma de darle a un modelo pequeño el conocimiento de libros recientes?**

## 0:30–1:30 · Los resultados

*[Pantalla: `tabla.png`.]*

> Comparamos cuatro estrategias con 50 preguntas escritas a mano sobre capítulos que el modelo **nunca vio** al entrenar. 40 se responden con el libro y 10 son del tema, pero el libro no las responde.
>
> - **A**, el modelo solo: F1 de ⟨F1_A⟩ y alucina en el ⟨ALU_A⟩ de las preguntas sin respuesta.
> - **B**, RAG: un buscador BM25 le pega 2 pasajes. El F1 sube a ⟨F1_B⟩.
> - **C**, memorizar: entrenamos el modelo con pregunta → respuesta sin pasajes. ⟨F1_C⟩: memorizar no generaliza a capítulos nuevos.
> - **D**, nuestro modelo: lo entrenamos con LoRA para **leer** pasajes, con el correcto, un distractor y casos donde la respuesta no está. F1 de ⟨F1_D⟩, y cuando el libro no lo dice, se abstiene en el ⟨COB_D⟩ de los casos.

*[Pantalla: `curvas.png`.]*

> El entrenamiento duró ⟨MIN_D⟩ minutos en una T4 gratuita, y la pérdida de validación baja junto con la de entrenamiento: no hay sobreajuste.

## 1:30–2:30 · En vivo

*[Pantalla: demo Gradio, brazo **D · LoRA + RAG**, modo **Pregunta**.]*

**1 · Responde citando** (~20 s)
*[Enviar: **"How much did OpenAI reportedly spend on cloud resources to train GPT-4?"** y abrir «Pasajes usados».]*
> Responde unos 100 millones de dólares y cita el pasaje [n]. Aquí está el pasaje, del libro *The Developer's Playbook for LLM Security*.

**2 · Sabe decir que no** (~20 s)
*[Enviar: **"How much did it cost in dollars to train GPT-5?"**]*
> Misma pregunta, pero sobre GPT-5. El buscador trae pasajes que hablan de costes, pero ninguno tiene la respuesta, y el modelo dice ***"The text doesn't say."*** Eso es lo que entrenamos: no inventar.

**3 · Socio de ideas** (~20 s)
*[Modo **Socio de ideas**. Enviar: **"How could we protect an AI agent that reads customer emails from prompt injection?"**]*
> Además de responder, propone ideas apoyadas en los libros, y cada idea cita el pasaje que la inspiró.

## 2:30–3:00 · Lo que aprendimos

*[Pantalla: `tabla.png` o la diapositiva final.]*

> ⟨Si D > C:⟩ **Memorizar no basta: hay que enseñarle a leer.** Un modelo pequeño no retiene un libro, pero sí puede aprender a usar el pasaje correcto y a reconocer cuándo no está.
> ⟨Si D ≈ B:⟩ **Un buen buscador hace la mayor parte del trabajo.** El entrenamiento aporta sobre todo la honestidad: abstenerse y citar.
>
> Todo es reproducible en Colab gratis: el código, las métricas y el adaptador están en el repo y en Hugging Face. Gracias.

---

## Antes de presentar (checklist)

- [ ] Colab con T4 encendido, notebook 03 corrido hasta la demo y **enlace `share=True` abierto** (dura 72 h).
- [ ] **Calentar el modelo:** enviar cada pregunta una vez antes. La primera generación es lenta, y así sabes qué va a responder.
- [ ] Si alguna pregunta del vivo da una respuesta mala, cámbiala por otra del set que salga bien. **No improvises preguntas nuevas.**
- [ ] Pestañas abiertas en orden: Gradio → `tabla.png` → `curvas.png`.
- [ ] Preguntas copiadas en un bloc de notas para pegarlas.
- [ ] Huecos `⟨…⟩` rellenados con `metricas.json`, y elegida la frase final según los resultados.
- [ ] **Plan B si se cae Colab:** capturas de pantalla de las 3 respuestas del vivo (hazlas al calentar).
- [ ] Ensayo cronometrado ×2. Si pasa de 3:00, recorta la explicación de C.

## Si preguntan

- **¿Por qué BM25 y no embeddings?** Es simple, no necesita GPU y en nuestro set de prueba trae el capítulo correcto en el ⟨RECALL⟩ de las preguntas. Ojo: reformulamos 4 preguntas para que el buscador las encontrara, así que con preguntas reales esa cifra probablemente sería más baja.
- **¿Por qué no un modelo más grande?** La pregunta es justo qué se puede hacer con uno pequeño y una GPU gratuita.
- **¿Cómo evitan hacer trampa?** Los 2 últimos capítulos de cada libro son de prueba: nunca se usaron para generar pares ni para entrenar.
- **¿Derechos de autor?** No subimos texto de los libros, solo código, métricas y el adaptador LoRA.
