# CamalJobs — Generador de CVs Adaptados ATS-Friendly

> **CLI + Dashboard web** en Python para adaptar tu CV a cada oferta **sin inventar nada**: detecta ofertas similares en caché, genera previews HTML y exporta PDFs optimizados para ATS y reclutadores.

**[Web (recomendado)](#dashboard-web)** · **[CLI](#cli)** · **[Instalación](#instalación)** · **[Comandos](#cli)** · **[Perfiles pre-generados](#perfiles-pre-generados-y-adaptados)** · **[Arquitectura](#arquitectura-y-código)** · **[Solución de problemas](#solución-de-problemas)** · **[Ética](#ética-y-honestidad)**

---

## Qué hace (y qué **no** hace)

| ✅ Hace | ❌ No hace |
|--------|-----------|
| Analiza similitud semántica (TF-IDF + Jaccard + SequenceMatcher) vs tu perfil maestro | **Inventa** skills, experiencias, fechas, títulos o certificaciones |
| Detecta ofertas idénticas en caché (hash de keywords + umbral 75%) y reutiliza | Sube niveles de skill (3→5) para "encajar" |
| Genera **CV adaptado por arquetipo** (cyber, infra, teaching, admin, fullstack, devops, data) | Cambia orden cronológico de la experiencia (requisito ATS) |
| Reordena bullets, tecnologías, skills, certificaciones, proyectos por relevancia al puesto | Modifica instituciones, títulos o fechas de educación |
| Produce **HTML preview** (efecto hoja A4 centrada) + **PDF real WeasyPrint** con márgenes 16/18mm | Añade foto si no existe |
| Dashboard web completo + CLI + systemd para auto-arranque | — |

**Regla de oro:** CERO INVENCIÓN. Solo reordena, prioriza y reformula lo que **ya existe** en `master_profile.json`.

---

## Vista rápida (3 min)

```bash
cd cv-studio
./venv/bin/python -m src.cli --dir . init          # 1. Crea plantilla del perfil
#                                                  # 2. Edita data/master_profile.json
#                                                  # 3. Pon tu foto en assets/foto.jpg
./venv/bin/python -m src.cli --dir . validate      # 4. Valida tu perfil
```

Para cada oferta: pega el texto en `data/job_offer.txt` → `check --generate --export-pdf`.

---

## Dashboard web (recomendado)

Interfaz visual **una pestaña por tarea**, sin tocar la terminal.

### Iniciar
```bash
cd cv-studio
./venv/bin/python web_main.py
# Abre http://localhost:8000
```

### Flujo un clic
| # | Acción |
|---|--------|
| 1 | Abre `http://localhost:8000` |
| 2 | Pestaña **Oferta** → pega texto (o "Cargar de data/job_offer.txt") |
| 3 | **Auto-generar CV + PDF** → analiza, detecta caché, genera preview + PDF real |
| 4 | Pestaña **Perfiles** → histórico con botones **Ver HTML / Ver PDF / Descargar / Eliminar** |

### Flujo paso a paso (control manual)
| # | Acción |
|---|--------|
| 1 | Pestaña **Oferta** → pega datos → **Analizar** |
| 2 | Revisa similitud % + keywords ✓/✗ |
| 3 | **Generar CV adaptado + PDF** → preview HTML + descarga |
| 4 | Pestaña **Perfiles** → histórico |

### Inicio automático al reiniciar la PC (systemd)
```bash
sudo cp camaljobs.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now camaljobs
# Ver estado: sudo systemctl status camaljobs
# Ver logs: journalctl -u camaljobs -f
```
> Ajusta `User=` y `WorkingDirectory=` en `camaljobs.service` si cambias de usuario/ruta.

---

## Instalación

```bash
cd cv-studio
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

**Dependencias clave** (`requirements.txt`):
| Paquete | Versión | Para qué |
|---------|---------|----------|
| `pydantic` | ≥2.7,<3 | Validación estricta del esquema |
| `jinja2` | ≥3.1,<4 | Plantillas HTML |
| `weasyprint` | ==59.0 | HTML → PDF |
| `pydyf` | ==0.10.0 | Backend PDF de WeasyPrint |
| `scikit-learn` + `numpy` | ≥1.4,<2 / ≥1.26,<2 | Similitud TF-IDF |
| `click` + `rich` | ≥8.1,<9 / ≥13.7,<14 | CLI bonito |
| `fastapi` + `uvicorn` + `python-multipart` | ≥0.109 / ≥0.27 / ≥0.0.6 | Dashboard web |

> **Linux (Debian/Ubuntu):** `sudo apt install libcairo2 libpango-1.0-0 libgdk-pixbuf-2.0-0`

---

## CLI (alternativa a la web)

```bash
./venv/bin/python -m src.cli --dir . validate                         # Valida el perfil
./venv/bin/python -m src.cli --dir . check                           # Analiza oferta en data/
./venv/bin/python -m src.cli --dir . check --generate --export-pdf   # Genera CV + PDF
ls output/                                                            # Ver resultado
```

### Comandos
| Comando | Descripción |
|---------|-------------|
| `init [--force]` | Crea plantilla de `master_profile.json` |
| `validate` | Valida esquema y muestra resumen |
| `check` | Analiza oferta vs perfil + busca en caché |
| `check --generate` | Si no hay caché similar, genera perfil adaptado |
| `check --generate --export-pdf` | Genera y exporta PDF directo |
| `check --use-cached` | Reutiliza perfil en caché (ignora `--generate`) |
| `list` | Lista perfiles en caché con score y fecha |
| `preview <id> [--export-pdf] [--no-photo]` | Vista previa HTML (+ PDF opcional) |
| `export <id> [-o archivo.pdf] [--no-photo]` | Exporta solo PDF |
| `clean --all` | Elimina todos los perfiles en caché |
| `clean --older-than <días>` | Elimina perfiles > N días |

| Flag | Efecto |
|------|--------|
| `--dir <path>` | Directorio base (default: `./cv-studio`) |
| `--no-photo` | Excluye foto del CV |
| `-o, --output` | Nombre personalizado del PDF |

---

## Perfiles pre-generados y adaptados

El repo incluye **7 ofertas de ejemplo** en `data/job_offers/` y un script para generarlos todos:

```bash
cd cv-studio
python3 generate_all_profiles.py
```

| Perfil | Arquetipo | Similitud | Headline adaptado | ID | Preview | PDF |
|--------|-----------|-----------|-------------------|-----|---------|-----|
| **Full-Stack Developer** | `fullstack` | 34.8% | Senior Full-Stack Developer \| React, Next.js, TypeScript, Node.js, PostgreSQL | `empresa-no-especific-empresa:-techstartup-20261124` | ✅ | ✅ |
| **Teaching / Docencia** | `teaching` | 22.6% | Docente de Programación, Redes y Ciberseguridad \| Python, Cisco, Algoritmos, Metodologías Ágiles | `empresa-no-especific-empresa:-instituto-t-20261124` | ✅ | ✅ |
| **Administration / Operaciones** | `administration` | 17.8% | Analista de Operaciones IT \| Windows Server, Linux, Active Directory, ITIL, Automatización | `empresa-no-especific-empresa:-grupo-empre-20261124` | ✅ | ✅ |
| **Infrastructure / Redes** | `infrastructure` | 14.7% | Ingeniero de Infraestructura y Redes \| AWS, Kubernetes, Terraform, Cisco, Linux | `empresa-no-especific-empresa:-infracloud--20261124` | ✅ | ✅ |
| **Cybersecurity / SOC** | `cybersecurity` | 12.2% | Cybersecurity Analyst \| SOC, SIEM, Threat Hunting, Python, Redes | `empresa-no-especific-empresa:-securetech--20261124` | ✅ | ✅ |
| **DevOps / Platform** | `devops` | 9.6% | DevOps / Platform Engineer \| Kubernetes, Terraform, ArgoCD, GitOps, Observabilidad | `empresa-no-especific-empresa:-platform-en-20261124` | ✅ | ✅ |
| **Data / IA** | `data_ia` | 6.5% | Data Engineer / ML Engineer \| Python, Airflow, Spark, Kubernetes, MLOps, Snowflake | `empresa-no-especific-empresa:-data-analyt-20261124` | ✅ | ✅ |

### Adaptación honesta por perfil (siguiendo `PROMPT_ADAPTAR.md`)

| Elemento | Cómo se adapta |
|----------|----------------|
| **Headline** | Template específico por arquetipo (no usa título de la oferta) |
| **Summary** | Enfocado en keywords del arquetipo + stack principal |
| **Skills** | Reordenados por categoría prioritaria del arquetipo |
| **Experiencia** | Orden cronológico **INTACTO** (requisito ATS) → bullets y techs reordenados por relevancia dentro de cada puesto |
| **Educación** | Solo 2 títulos reales (eliminada falsa "Análisis de Datos e IA") |
| **Certificaciones/Proyectos** | Reordenados por relevancia al arquetipo |
| **Missing keywords** | Registrados en `missing_keywords` + notas para entrevista |

---

### Empleos (ofertas reales)

Nueva pestaña **Empleos** en el dashboard con tabla de ofertas reales (remotas o en Mendoza) para tus perfiles, con filtros (búsqueda, perfil, modalidad, tamaño de página) y paginación. Los datos viven en `data/jobs.json` y se sirven vía `/api/jobs`.

Para actualizar las ofertas con Kilo:
1. Copiá el prompt del bloque "Actualizar ofertas con Kilo" (o usá el comando `/scrape-jobs`).
2. Pegalo en Kilo para que busque ofertas reales/vigentes con URL directa y las agregue a `data/jobs.json` sin duplicar.

**Regla:** solo ofertas reales y vigentes; nada inventado.

---

## Flujo de trabajo

### Primera vez
```bash
./venv/bin/python -m src.cli --dir . init
# Edita data/master_profile.json con tus datos reales
# Pon tu foto en assets/foto.jpg (cualquier jpg/png/webp/gif)
./venv/bin/python -m src.cli --dir . validate
```

### Para cada oferta nueva (CLI)
```bash
# 1. Pega el texto en data/job_offer.txt
#    (primera línea = título; busca "Empresa:" o "Company:" para empresa)
# 2. Analiza match y caché
./venv/bin/python -m src.cli --dir . check
# 3. Si similitud < 75% y no hay caché → genera CV adaptado
./venv/bin/python -m src.cli --dir . check --generate --export-pdf
# 4. Revisa output/ (abre preview_<id>.html antes de imprimir)
```

### Reutilizar perfiles previos
```bash
./venv/bin/python -m src.cli --dir . list
./venv/bin/python -m src.cli --dir . preview <id> --export-pdf
./venv/bin/python -m src.cli --dir . export <id> -o "CV_NaranjaX.pdf"
```

---

## Dónde está cada archivo

```
cv-studio/
├── web_main.py                 # Servidor FastAPI (dashboard web)
├── camaljobs.service           # Servicio systemd (auto-arranque)
├── generate_all_profiles.py    # Script para generar los 7 perfiles de ejemplo
├── requirements.txt
├── README.md
├── PROMPT_ADAPTAR.md           # Reglas estrictas anti-invención
├── assets/                     # Foto de perfil (cualquier jpg/png/webp/gif)
├── data/
│   ├── master_profile.json     # ★ Perfil maestro (fuente única de verdad)
│   ├── job_offer.txt           # ★ Oferta actual
│   └── job_offers/             # 7 ofertas de ejemplo (cyber, infra, teaching, admin, fullstack, devops, data)
├── profiles/                   # Caché de perfiles generados
│   ├── index.json              # Índice histórico (hash, keywords, score)
│   └── <id>.json               # Perfil adaptado completo
├── output/                     # PDFs y HTMLs finales
│   ├── preview_<id>.html       # Vista previa en navegador (efecto hoja A4)
│   └── CV_<nombre>_<id>.pdf    # PDF final
├── templates/
│   ├── cv_ats.html             # Plantilla CV (HTML5 + CSS3, ATS-friendly)
│   └── dashboard.html          # Dashboard web (FastAPI + Jinja2)
├── src/
│   ├── __init__.py
│   ├── schema.py               # Modelos Pydantic estrictos (MasterProfile, JobOffer, GeneratedProfile…)
│   ├── similarity.py           # Motor TF-IDF + Jaccard + SequenceMatcher
│   ├── adapter.py              # NUEVO: Motor de adaptación por arquetipo (7 arquetipos)
│   ├── renderer.py             # Jinja2 + WeasyPrint (HTML → PDF con file:// para fotos)
│   ├── cli.py                  # Orquestador CLI (argparse)
│   └── web_main.py             # Servidor FastAPI + endpoints
├── PROMPT_ADAPTAR.md           # Reglas estrictas anti-invención
└── README.md
```

| Quiero… | Archivo |
|---------|---------|
| Editar mi perfil | `data/master_profile.json` |
| Editar la oferta actual | `data/job_offer.txt` |
| Cambiar mi foto | `assets/` (cualquier jpg/png/webp/gif, se auto-detecta) |
| Ver perfiles generados | `profiles/<id>.json` |
| Ver PDFs generados | `output/` |
| Cambiar el diseño del CV | `templates/cv_ats.html` |
| Ajustar reglas de adaptación | `PROMPT_ADAPTAR.md` |
| Agregar ofertas de ejemplo | `data/job_offers/*.txt` |

---

## Cómo funciona la similitud y la caché

El motor combina tres métricas:

| Métrica | Peso | Qué mide |
|---------|------|----------|
| **TF-IDF** | 50% | Similitud semántica del texto completo |
| **Jaccard** | 30% | Intersección/unión de keywords técnicas |
| **SequenceMatcher** | 20% | Similitud secuencial del texto |

**Umbral de caché:** 75% (configurable en `SimilarityEngine(threshold=0.75)`).

Si una oferta tiene **mismo hash de keywords** y **score ≥ 75%**, se reutiliza el perfil guardado (no se genera duplicado).

---

## Personalización

### Cambiar la plantilla visual
Edita `templates/cv_ats.html` (HTML5 + CSS3 embebido, una columna, márgenes 16/18mm). Variables disponibles:
- `profile` — `MasterProfile` completo
- `photo_enabled` — boolean
- `resolved_photo_path` — `file://` para PDF, `/assets/...` para HTML
- `generated` — `GeneratedProfile` (matched/missing keywords, notes)

### Ajustar pesos de similitud
```python
engine = SimilarityEngine(
    tfidf_weight=0.5,
    jaccard_weight=0.3,
    sequence_weight=0.2,
    threshold=0.75
)
```

### Agregar campos al perfil
1. Extiende modelos en `src/schema.py`
2. Actualiza `adapter.py` si necesitas adaptación por arquetipo
3. Ajusta `templates/cv_ats.html` para mostrar nuevos campos

### Agregar nuevo arquetipo
Edita `src/adapter.py` → diccionario `ARCHETYPES` con:
```python
"nuevo_arquetipo": {
    "target_roles": [...],
    "headline_template": "...",
    "summary_focus": [...],
    "skill_priority": ["Herramientas", "Frameworks", ...],
    "experience_keywords": ["keyword1", "keyword2", ...]
}
```

---

## Solución de problemas

| Error | Causa | Solución |
|-------|-------|----------|
| `ModuleNotFoundError: weasyprint` | Faltan librerías del sistema | `sudo apt install libcairo2 libpango-1.0-0 libgdk-pixbuf-2.0-0` |
| `ValidationError: skills > 50` | Demasiadas skills en JSON | Máx. 50 skills (reduce en `master_profile.json`) |
| `Experience must be ordered…` | Experiencia no ordenada | Ordena por `start_date` descendente |
| PDF vacío / error WeasyPrint | CSS complejo no soportado | Simplifica `cv_ats.html` o usa `--no-photo` |
| `TypeError: PDF.__init__() takes 1 positional argument…` | Versión incompatible weasyprint/pydyf | Usa `weasyprint==59.0` + `pydyf==0.10.0` |
| `Foto: No` en validate | Foto no existe o mal nombre | Usa `assets/foto.jpg` (minúsculas, JPG) o cualquier img en `assets/` |
| `cannot use 'tuple' as a dict key` | Bug caché Jinja2 en Starlette | `cache_size=0` en `Environment` (ya aplicado en `web_main.py`) |

---

## Arquitectura y código (para desarrolladores)

### Módulos clave

| Archivo | Responsabilidad |
|---------|-----------------|
| `src/schema.py` | Modelos Pydantic v2 estrictos: `MasterProfile`, `JobOffer`, `GeneratedProfile`, `ProfileIndex`, `ProfileIndexEntry`, `Skill`, `Experience`, `Education`, `Certification`, `Project`, `Language`, enums `SkillCategory`, `EmploymentType`, `WorkModality`, `SeniorityLevel` |
| `src/similarity.py` | `SimilarityEngine`: TF-IDF (sklearn) + Jaccard + SequenceMatcher; `extract_keywords`, `compute_keywords_hash`, `is_similar_cached` |
| `src/adapter.py` | **NUEVO** `create_adapted_profile()`: detecta arquetipo → adapta headline, summary, skills, experience, education, certs, projects por arquetipo; mantiene orden cronológico de experiencia |
| `src/renderer.py` | `CVRenderer`: Jinja2 (cache deshabilitado) + WeasyPrint; `_resolve_photo_path` auto-detecta imagen en `assets/`; `render_pdf_html` usa `file://` para PDF |
| `src/cli.py` | CLI con argparse: `init`, `validate`, `check`, `list`, `preview`, `export`, `clean` |
| `src/web_main.py` | FastAPI + Jinja2 (cache_size=0); endpoints REST + HTML dashboard; static mounts `/output`, `/assets` |
| `templates/cv_ats.html` | Plantilla ATS-friendly: una columna, `@page { margin: 16mm 18mm }`, `cv-container` con padding 4mm, `@media print` limpio |
| `templates/dashboard.html` | Dashboard SPA: tabs (Dashboard, Perfiles, Perfil Maestro, Oferta), botones Ver HTML / Ver PDF real / Descargar / Eliminar |

### Endpoints web (API)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Dashboard HTML |
| `GET` | `/api/profile` | Perfil maestro (JSON) |
| `POST` | `/api/profile` | Actualizar perfil |
| `GET` | `/api/offers/current` | Oferta actual |
| `POST` | `/api/offers/current` | Guardar oferta |
| `POST` | `/api/analyze` | Analizar oferta vs perfil + caché |
| `POST` | `/api/generate` | Generar CV adaptado + PDF |
| `POST` | `/api/auto-generate` | **Un clic**: analiza + caché + genera + preview/PDF |
| `GET` | `/api/profiles/{id}/preview` | HTML preview (efecto hoja A4 centrada) |
| `GET` | `/api/profiles/{id}/preview-pdf` | **PDF real WeasyPrint** con márgenes `@page` |
| `GET` | `/api/profiles/{id}/pdf` | Descargar PDF final |
| `DELETE` | `/api/profiles/{id}` | Eliminar perfil de caché |
| `POST` | `/api/upload-photo` | Subir foto (mantiene extensión original) |
| `POST` | `/api/clean-cache` | Limpiar caché (`all=true` o `older_than_days`) |

---

## Ejemplo completo (CLI)

```bash
# Setup inicial (una vez)
cd cv-studio
./venv/bin/python -m src.cli --dir . init
# → Edita data/master_profile.json
# → Pon tu foto en assets/foto.jpg
./venv/bin/python -m src.cli --dir . validate

# Oferta: "IAM Cybersecurity Analyst JR - Naranja X"
# 1. Pega el texto en data/job_offer.txt
# 2. Analiza
./venv/bin/python -m src.cli --dir . check
# → Similitud 12.2%; faltantes: aws, azure, entra id, iam, oauth, saml…

# 3. Genera CV adaptado honesto + PDF
./venv/bin/python -m src.cli --dir . check --generate --export-pdf

# 4. Revisa
xdg-open output/preview_naranja-x-iam-cybersecurity-an-20261124.html
xdg-open output/CV_Nicolás_Contigliani_naranja-x-iam-cybersecurity-an-20261124.pdf

# 5. Si aplicas a otra oferta similar después
./venv/bin/python -m src.cli --dir . check --use-cached
# → Reutiliza el perfil si score ≥ 75% y mismo hash de keywords
```

---

## Ética y honestidad

> **Regla de oro:** **CERO INVENCIÓN**. Solo reordena, prioriza y reformula lo que **ya existe** en tu `master_profile.json`.

- Skills faltantes → van a `missing_keywords` y `adaptation_notes` como "área a destacar/aprender".
- Niveles de skill → **inmutables** (no subas 3→5 para "encajar").
- Fechas, empresas, títulos → **inmutables**.
- Certificaciones que no tienes → **nunca se agregan**.
- Orden cronológico de experiencia → **inmutable** (requisito ATS).

El sistema externaliza la decisión: si falta algo, se ve en `missing_keywords` y se gestiona en la entrevista con transparencia. Ver `PROMPT_ADAPTAR.md`.

---

## Licencia

Uso personal. Código abierto para adaptarlo a tus necesidades.# cv-studio
