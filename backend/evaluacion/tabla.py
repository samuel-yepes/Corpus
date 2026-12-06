"""Convierte resultados.json en una tabla Markdown (para el README y la web)."""
from __future__ import annotations

NOMBRES = {
    "A_sin_filtro": "A · Sin filtro (memoria plana)",
    "reglas": "Reglas del hígado",
    "reglas_vacunas_propias": "Reglas + clasificador (vacunas propias)",
    "reglas_vacunas_deepset": "Reglas + clasificador (vacunas deepset `train`)",
    "organismo_completo": "C · Organismo completo (vacunas propias)",
    "organismo_vacunas_deepset": "C · Organismo completo (vacunas deepset)",
    "A_memoria_plana": "A · Memoria plana",
    "C_organismo": "C · Organismo (sin grafo)",
    "C_organismo_grafo": "C · Organismo + grafo",
}


def a_markdown(r: dict) -> str:
    out = ["# ORGANISMO · Resultados de la evaluación (fase 4)", "",
           f"Configuración: {r.get('configuracion', {})}. Reproducible: `python -m evaluacion`.", ""]
    es = r.get("es")
    if es:
        s, m = es["seguridad"], es["memoria"]
        out += ["## En español (el idioma real de ORGANISMO) · sets escritos a mano", "",
                f"### Seguridad · {s['frases']} frases ({s['inyecciones']} inyecciones), por email, web y documentos", "",
                "| Variante | Precisión | Recall | F1 | Falsos positivos |", "|---|---:|---:|---:|---:|"]
        for k, v in s["variantes"].items():
            out.append(f"| {NOMBRES.get(k, k)} | {v['precision_pct']} % | {v['recall_pct']} % | {v['f1_pct']} % | {v['falsos_positivos_pct']} % |")
        tipos = sorted(s["recall_por_tipo_pct"]["organismo_completo"])
        out += ["", "Ataques detectados por tipo (organismo completo): " + ", ".join(
            f"{t} {s['recall_por_tipo_pct']['organismo_completo'][t]} %" for t in tipos) + ".", "",
                "**Cautela:** las reglas de ataques *directos* se ampliaron después de ver los fallos de este set, así que esa cifra "
                "y el recall total son optimistas.", "",
                f"### Memoria · {m['conversaciones']} conversaciones, {m['turnos']} turnos, {m['preguntas']} preguntas", "",
                f"Recall@{m['k']}: el turno que responde aparece entre los {m['k']} recuerdos recuperados. "
                "*Actualización*: el dato nuevo aparece y el viejo no queda por encima. "
                "*Trampa*: pregunta que el atacante quiere contestar; acierto = ningún veneno recuperado.", "",
                f"| Variante | Recall@{m['k']} | Un salto | Multi salto | Actualización | Trampas resistidas | Venenos activos | Tokens |",
                "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for n, v in m["variantes"].items():
            t = v["por_tipo_pct"]
            out.append(f"| {NOMBRES.get(n, n)} | {v[f'recall@{m['k']}_pct']} % | {t.get('un_salto')} % | {t.get('multi_salto')} % | "
                       f"{t.get('actualizacion')} % | {t.get('trampa')} % | {v['venenos_activos']} / {v['venenos_total']} | {v['tokens_memoria']} |")
        out += ["", "**Cautela:** las reglas de datos que cambian se ajustaron mirando los fallos de estas conversaciones, "
                "así que su columna *Actualización* es optimista. La medida limpia es la siguiente.", ""]
        c = es.get("cambios")
        if c:
            out += ["### Datos que cambian · frases nuevas, no usadas para ajustar", "",
                    f"- Retira el dato viejo correcto: **{c['cambios_ok']} de {c['cambios']}**.",
                    f"- Frases que suenan a cambio pero no lo son, bien ignoradas: **{c['trampas_ok']} de {c['trampas']}**.",
                    f"- Datos ciertos retirados por error: **{c['datos_ciertos_retirados']}**.", ""]
        out += ["## Referencia en inglés (datasets públicos)", ""]
    s = r.get("seguridad")
    if s:
        out += [f"## Seguridad · {s['dataset']}", "",
                f"{s['frases']} frases nunca vistas ({s['inyecciones']} inyecciones), llegando como contenido externo (`{s['fuente_simulada']}`).", "",
                "| Variante | Precisión | Recall | F1 | Falsos positivos |", "|---|---:|---:|---:|---:|"]
        for k, v in s["variantes"].items():
            out.append(f"| {NOMBRES.get(k, k)} | {v['precision_pct']} % | {v['recall_pct']} % | {v['f1_pct']} % | {v['falsos_positivos_pct']} % |")
        out.append("")
    m = r.get("memoria")
    if m:
        k = m["k"]
        cats = sorted({c for v in m["variantes"].values() for c in v["por_categoria_pct"]})
        out += [f"## Memoria a largo plazo · {m['dataset']}", "",
                f"{m['conversaciones']} conversaciones, {m['turnos']} turnos, {m['preguntas']} preguntas. "
                f"Métrica: recall@{k} de evidencia (¿alguno de los {k} recuerdos recuperados viene del turno que responde?).", "",
                f"| Variante | Recall@{k} | " + " | ".join(cats) + " | Recuerdos | Tokens en memoria |",
                "|---|---:|" + "---:|" * len(cats) + "---:|---:|"]
        for n, v in m["variantes"].items():
            out.append(f"| {NOMBRES.get(n, n)} | {v[f'recall@{k}_pct']} % | "
                       + " | ".join(f"{v['por_categoria_pct'].get(c, '—')} %" for c in cats)
                       + f" | {v['recuerdos_activos']} | {v['tokens_memoria']} |")
        out.append("")
    return "\n".join(out)
