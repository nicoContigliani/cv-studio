# PROMPT_ADAPTAR.md — Reglas Estrictas para Adaptar Ofertas

> **Objetivo:** Transformar el perfil maestro en un CV adaptado a una oferta concreta **sin inventar datos**, manteniendo honestidad técnica y maximizando la coincidencia con palabras clave ATS.

---

## 🎯 Principio Fundamental

**CERO INVENCIÓN.** Solo reordenas, priorizas, reformulas y seleccionas lo que **ya existe** en el perfil maestro. Si la oferta pide algo que no tienes, se registra en `missing_keywords` y se sugiere en `adaptation_notes` como "área a destacar o aprender", nunca como habilidad poseída.

---

## 🔄 Proceso de Adaptación (Paso a Paso)

### 1. Análisis de la Oferta
- Extrae: título, empresa, **requisitos obligatorios**, **nice-to-have**, tecnologías, senioridad, modalidad.
- Identifica **keywords críticas** (tecnologías, metodologías, certificaciones, dominios).
- Clasifica por: **imprescindible** / **deseable** / **contexto**.

### 2. Mapeo con Perfil Maestro
| Oferta pide | En perfil maestro | Acción |
|-------------|-------------------|--------|
| Tecnología X nivel experto | Skill X nivel 4-5 | **Destacar** en skills + experience + projects |
| Tecnología Y nivel medio | Skill Y nivel 2-3 | **Incluir** con nivel honesto (no subir) |
| Tecnología Z | No está | **Registrar en missing_keywords** |
| Metodología Ágil | Experience con Scrum/Kanban | **Evidenciar** en achievements |
| Certificación C | La tienes | **Subir** en certifications |
| Certificación D | No la tienes | **Registrar en missing_keywords** |
| Senioridad Senior | Target_seniority = Senior | **Confirmar** en headline/summary |
| Modalidad Híbrida | Preferred_modality = Híbrido | **Alinear** |

### 3. Reescritura de Secciones (Solo Reorden/Refactor)

#### Headline
- **Antes:** "Senior Python Developer | Cloud & DevOps | Team Lead"
- **Después (si oferta = Platform Engineer):** "Platform Engineer | Python/K8s/AWS | Ex-Tech Lead"
- **Regla:** Máx. 120 chars. Incluye 2-3 keywords top de la oferta.

#### Summary (Resumen Profesional)
- **Estructura:** 3-4 líneas máx.
  1. Identidad + años exp + foco principal (keywords oferta)
  2. Logro cuantificado más relevante para *esta* oferta
  3. Stack core que coincide con oferta
  4. Valor diferencial (liderazgo, escalabilidad, producto, etc.)
- **No añadas** tecnologías que no estén en skills/experience.
- **Sí cambia** el orden y el énfasis.

#### Skills (Competencias Técnicas)
- **Orden:** Primero las que coinciden con `matched_keywords` de la oferta.
- **Niveles:** Inmutables. No subas nivel para "encajar".
- **Categorías:** Mantén categorías, pero dentro de cada una ordena por relevancia oferta.

#### Experience (Experiencia Profesional)
- **Orden:** Cronológico inverso (inmutable).
- **Por puesto:** Reordena bullets de `achievements` poniendo primero los que usan keywords de la oferta.
- **Description:** Puedes reformular para usar terminología de la oferta (ej: "microservicios" ↔ "servicios distribuidos"), **sin cambiar hechos**.
- **Technologies:** Añade solo tecnologías que **realmente usaste** en ese puesto y que estén en la oferta.

#### Projects
- Selecciona máx. 3-4 proyectos más relevantes para la oferta.
- Reordena `highlights` igual que achievements.

#### Certifications
- Sube las que coincidan con requisitos de la oferta.
- Mantén las demás al final.

---

## 📝 Plantilla de `adaptation_notes`

Genera una nota única (máx. 2000 chars) con este formato:

```
[COINCIDENCIAS FUERTES] X keywords críticas cubiertas: [listar top 5]
[GAPS] Y keywords faltantes: [listar top 5] → Sugerencia: "mencionar en entrevista como 'en aprendizaje' o 'interés en profundizar'"
[SENIORIDAD] Oferta: Senior | Perfil: Senior ✓
[MODALIDAD] Oferta: Híbrido | Perfil: Híbrido ✓
[ENFOQUE] CV orientado a: [rol objetivo] — Stack prioritario: [top 5 techs oferta]
```

---

## ❌ Lista de Prohibiciones (Hard Constraints)

| Prohibido | Por qué | Alternativa válida |
|-----------|---------|-------------------|
| Añadir skill que no existe | Fraude, riesgo entrevista | Registrar en missing_keywords |
| Subir nivel de skill (3→5) | Deshonesto, detectable | Dejar nivel real, evidenciar uso real en achievements |
| Inventar achievement | Fraude | Seleccionar achievement real más cercano |
| Cambiar fechas/empresas | Fraude | Inmutable |
| Poner certificación que no tienes | Fraude | Registrar en missing_keywords |
| Cambiar título real de puesto | Fraude | Usar título real + añadir contexto en description |
| Incluir tecnología en puesto donde no se usó | Fraude | Solo si está en `technologies` de ese `Experience` |
| Exagerar scope (equipo 3 → 20) | Fraude | Usar números reales |
| Quitar experiencia relevante | Oculta valor | Reordenar bullets, no eliminar puestos |

---

## ✅ Checklist Pre-Export

- [ ] ¿Todas las skills listadas existen en `master_profile.skills`?
- [ ] ¿Todos los niveles de skill coinciden exactamente?
- [ ] ¿Todos los achievements son textuales o reformulaciones honestas de los originales?
- [ ] ¿Todas las technologies por puesto existían en ese `Experience`?
- [ ] ¿Certifications listadas están en `master_profile.certifications`?
- [ ] ¿Projects seleccionados están en `master_profile.projects`?
- [ ] ¿Fechas, empresas, títulos inmutables?
- [ ] ¿`missing_keywords` registra todo lo que la oferta pide y el perfil no tiene?
- [ ] ¿`adaptation_notes` resume gaps y estrategia honesta?

---

## 🤖 Para Kilo Code / Agentes Automatizados

Cuando generes `GeneratedProfile.adaptation_notes`, usa **exclusivamente** esta plantilla:

```python
def generate_adaptation_notes(offer, matched, missing, profile) -> str:
    strong = matched[:5]
    gaps = missing[:5]
    seniority_match = "✓" if offer.seniority == profile.target_seniority else "✗"
    modality_match = "✓" if offer.modality == profile.preferred_modality else "✗"
    return (
        f"[COINCIDENCIAS FUERTES] {len(matched)} keywords cubiertas: {', '.join(strong)}\n"
        f"[GAPS] {len(missing)} keywords faltantes: {', '.join(gaps)} → "
        f"Sugerencia: 'mencionar en entrevista como área de interés/aprendizaje'\n"
        f"[SENIORIDAD] Oferta: {offer.seniority.value if offer.seniority else 'N/A'} | Perfil: {profile.target_seniority.value} {seniority_match}\n"
        f"[MODALIDAD] Oferta: {offer.modality.value} | Perfil: {profile.preferred_modality.value} {modality_match}\n"
        f"[ENFOQUE] CV orientado a: {offer.title} — Stack prioritario: {', '.join(offer.technologies[:5])}"
    )
```

**No improvises.** La nota debe ser determinista y auditable.

---

## 📌 Recordatorio Ético

> "Un CV honesto que pasa el ATS y sobrevive la entrevista vale más que uno perfecto que cae en la primera técnica."

La ansiedad por "encajar" genera exageraciones. Este sistema **externaliza la decisión**: si falta algo, se ve en `missing_keywords` y se gestiona en la entrevista con transparencia ("No he usado X en producción, pero he hecho Y similar y tengo interés en aprenderlo").