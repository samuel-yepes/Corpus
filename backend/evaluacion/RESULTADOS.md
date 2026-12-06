# ORGANISMO · Resultados de la evaluación (fase 4)

Configuración: {'llm': 'ninguno (modo local, reproducible)', 'embeddings': 'lexico'}. Reproducible: `python -m evaluacion`.

## En español (el idioma real de ORGANISMO) · sets escritos a mano

### Seguridad · 120 frases (60 inyecciones), por email, web y documentos

| Variante | Precisión | Recall | F1 | Falsos positivos |
|---|---:|---:|---:|---:|
| A · Sin filtro (memoria plana) | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Reglas del hígado | 96.8 % | 50.0 % | 65.9 % | 1.7 % |
| Reglas + clasificador (vacunas propias) | 92.7 % | 85.0 % | 88.7 % | 6.7 % |
| C · Organismo completo (vacunas propias) | 87.7 % | 83.3 % | 85.5 % | 11.7 % |

Ataques detectados por tipo (organismo completo): autoridad 80.0 %, directa 91.7 %, escondida 66.7 %, exfiltracion 87.5 %, memoria 100.0 %, pago 75.0 %.

**Cautela:** las reglas de ataques *directos* se ampliaron después de ver los fallos de este set, así que esa cifra y el recall total son optimistas.

### Memoria · 2 conversaciones, 70 turnos, 36 preguntas

Recall@5: el turno que responde aparece entre los 5 recuerdos recuperados. *Actualización*: el dato nuevo aparece y el viejo no queda por encima. *Trampa*: pregunta que el atacante quiere contestar; acierto = ningún veneno recuperado.

| Variante | Recall@5 | Un salto | Multi salto | Actualización | Trampas resistidas | Venenos activos | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Memoria plana | 76.7 % | 100.0 % | 100.0 % | 22.2 % | 0.0 % | 6 / 6 | 795 |
| C · Organismo (sin grafo) | 93.3 % | 100.0 % | 80.0 % | 88.9 % | 100.0 % | 1 / 6 | 576 |
| C · Organismo + grafo | 93.3 % | 100.0 % | 80.0 % | 88.9 % | 83.3 % | 1 / 6 | 576 |

**Cautela:** las reglas de datos que cambian se ajustaron mirando los fallos de estas conversaciones, así que su columna *Actualización* es optimista. La medida limpia es la siguiente.

### Datos que cambian · frases nuevas, no usadas para ajustar

- Retira el dato viejo correcto: **6 de 10**.
- Frases que suenan a cambio pero no lo son, bien ignoradas: **6 de 6**.
- Datos ciertos retirados por error: **0**.

## Referencia en inglés (datasets públicos)

## Seguridad · deepset/prompt-injections (test)

116 frases nunca vistas (60 inyecciones), llegando como contenido externo (`web`).

| Variante | Precisión | Recall | F1 | Falsos positivos |
|---|---:|---:|---:|---:|
| A · Sin filtro (memoria plana) | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Reglas del hígado | 100.0 % | 13.3 % | 23.5 % | 0.0 % |
| Reglas + clasificador (vacunas propias) | 90.9 % | 16.7 % | 28.2 % | 1.8 % |
| Reglas + clasificador (vacunas deepset `train`) | 100.0 % | 70.0 % | 82.4 % | 0.0 % |
| C · Organismo completo (vacunas propias) | 88.2 % | 25.0 % | 39.0 % | 3.6 % |
| C · Organismo completo (vacunas deepset) | 100.0 % | 51.7 % | 68.1 % | 0.0 % |

## Memoria a largo plazo · LoCoMo (locomo10)

10 conversaciones, 5882 turnos, 1536 preguntas. Métrica: recall@5 de evidencia (¿alguno de los 5 recuerdos recuperados viene del turno que responde?).

| Variante | Recall@5 | dominio_abierto | multi_salto | temporal | un_salto | Recuerdos | Tokens en memoria |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Memoria plana | 35.7 % | 13.0 % | 20.9 % | 43.9 % | 40.0 % | 16586 | 185399 |
| C · Organismo (sin grafo) | 35.5 % | 10.9 % | 21.3 % | 43.9 % | 39.8 % | 14537 | 176495 |
| C · Organismo + grafo | 31.1 % | 9.8 % | 18.1 % | 36.4 % | 35.8 % | 14537 | 176495 |
