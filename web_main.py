from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Optional
import json
import shutil
import re

from fastapi import FastAPI, Form, File, UploadFile, HTTPException, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.schema import (
    MasterProfile, JobOffer, GeneratedProfile, ProfileIndex, ProfileIndexEntry,
    ContactInfo, Skill, SkillCategory, Experience, EmploymentType,
    WorkModality, Education, Certification, Project, Language, SeniorityLevel
)
from src.similarity import SimilarityEngine
from src.adapter import create_adapted_profile
from src.renderer import create_renderer, CVRenderer
from src.job_search import search_jobs

from jinja2 import Environment, FileSystemLoader, select_autoescape


# Profile type detection
TYPE_KEYWORDS = {
    "desarrollo": ["developer", "desarrollador", "fullstack", "full-stack", "frontend", "backend", "programador", "software engineer", "web developer", "react", "vue", "angular", "node", "python", "java", "php", "laravel", "django", "spring", "nestjs", "express", "next.js", "nextjs"],
    "infraestructura": ["devops", "sre", "infraestructura", "infrastructure", "cloud", "aws", "azure", "gcp", "kubernetes", "docker", "terraform", "ansible", "ci/cd", "jenkins", "gitlab", "github actions", "linux", "sysadmin", "system admin", "platform engineer"],
    "datos": ["data", "datos", "machine learning", "ml", "ai", "inteligencia artificial", "data scientist", "data engineer", "analytics", "big data", "spark", "hadoop", "sql", "nosql", "mongodb", "postgresql", "data analyst", "business intelligence", "bi", "etl"],
    "mobile": ["mobile", "móvil", "ios", "android", "flutter", "react native", "swift", "kotlin", "xamarin", "ionic", "app developer", "aplicaciones móviles"],
    "seguridad": ["security", "seguridad", "cybersecurity", "ciberseguridad", "pentest", "ethical hacker", "iam", "identity", "access management", "soc", "siem", "vulnerability", "compliance", "iso 27001"],
    "qa": ["qa", "quality assurance", "testing", "tester", "test engineer", "automation", "selenium", "cypress", "playwright", "jest", "pytest", "junit", "quality engineer"]
}

TYPE_LABELS = {
    "desarrollo": "💻 Desarrollo",
    "infraestructura": "☁️ Infraestructura",
    "datos": "📊 Datos / IA",
    "mobile": "📱 Mobile",
    "seguridad": "🔒 Seguridad",
    "qa": "🧪 QA / Testing",
    "otro": "📦 Otros"
}

def detect_profile_type(title: str, company: str, description: str = "") -> str:
    text = (title + " " + company + " " + description).lower()
    scores = {}
    for type_name, keywords in TYPE_KEYWORDS.items():
        scores[type_name] = sum(1 for k in keywords if k in text)
    max_type = max(scores.items(), key=lambda x: x[1])
    return max_type[0] if max_type[1] > 0 else "otro"


BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
PROFILES_DIR = BASE_DIR / "profiles"
OUTPUT_DIR = BASE_DIR / "output"
TEMPLATES_DIR = BASE_DIR / "templates"
ASSETS_DIR = BASE_DIR / "assets"

renderer: CVRenderer
similarity_engine: SimilarityEngine
master_profile: MasterProfile
profile_index: ProfileIndex

# Custom Jinja2 environment with cache disabled to avoid the tuple/dict key bug
jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(['html', 'xml']),
    trim_blocks=True,
    lstrip_blocks=True,
    cache_size=0  # Disable cache to avoid "cannot use 'tuple' as a dict key" bug
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global renderer, similarity_engine, master_profile, profile_index
    
    renderer = create_renderer(BASE_DIR)
    similarity_engine = SimilarityEngine()
    
    # Load master profile
    profile_path = DATA_DIR / "master_profile.json"
    if profile_path.exists():
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        master_profile = MasterProfile(**data)
        similarity_engine.fit_master_profile(master_profile)
    else:
        master_profile = None
    
    # Load index
    index_path = PROFILES_DIR / "index.json"
    if index_path.exists():
        data = json.loads(index_path.read_text(encoding="utf-8"))
        profile_index = ProfileIndex(**data)
    else:
        profile_index = ProfileIndex(entries=[])
    
    yield


app = FastAPI(title="CamalJobs Dashboard", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=TEMPLATES_DIR), name="static")
app.mount("/output", StaticFiles(directory=OUTPUT_DIR), name="output")
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


def render_template(template_name: str, context: dict) -> HTMLResponse:
    """Render template with custom Jinja2 env (cache disabled)."""
    template = jinja_env.get_template(template_name)
    html = template.render(**context)
    return HTMLResponse(content=html)


class JobOfferInput(BaseModel):
    title: str
    company: str
    description: str
    requirements: str = ""
    responsibilities: str = ""
    location: str = ""
    modality: str = "Híbrido"
    employment_type: str = "Tiempo completo"
    seniority: Optional[str] = None
    salary_range: str = ""
    technologies: list[str] = []
    nice_to_have: list[str] = []


class GenerateRequest(BaseModel):
    use_cached: bool = False
    photo_enabled: bool = True
    lang: str = "es"


def save_master_profile(profile: MasterProfile):
    profile_path = DATA_DIR / "master_profile.json"
    profile.updated_at = profile.updated_at.__class__.today()
    profile_path.write_text(profile.model_dump_json(indent=2, ensure_ascii=False), encoding="utf-8")


def save_index():
    index_path = PROFILES_DIR / "index.json"
    renderer.save_index(profile_index, index_path)


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    entries = []
    for entry in profile_index.entries:
        profile_path = Path(entry.profile_path)
        exists = profile_path.exists()
        
        # Load profile to get additional metadata
        profile_type = "otro"
        matched_keywords = []
        missing_keywords = []
        seniority = ""
        from_cache = False
        
        if exists:
            try:
                generated = renderer.load_profile_json(entry.id)
                if generated:
                    profile_type = detect_profile_type(entry.job_title, entry.company, generated.profile_data.summary)
                    matched_keywords = generated.matched_keywords
                    missing_keywords = generated.missing_keywords
                    seniority = generated.profile_data.target_seniority.value if hasattr(generated.profile_data.target_seniority, 'value') else str(generated.profile_data.target_seniority)
            except Exception:
                pass
        
        # Determine if from cache (based on similarity threshold)
        from_cache = entry.similarity_score >= 0.75
        
        entries.append({
            "id": entry.id,
            "job_title": entry.job_title,
            "company": entry.company,
            "similarity_score": entry.similarity_score,
            "created_at": str(entry.created_at),
            "exists": exists,
            "has_pdf": (OUTPUT_DIR / f"CV_{master_profile.full_name.replace(' ', '_')}_{entry.id}.pdf").exists() if master_profile else False,
            "profile_type": profile_type,
            "profile_type_label": TYPE_LABELS.get(profile_type, TYPE_LABELS["otro"]),
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
            "seniority": seniority,
            "from_cache": from_cache
        })
    
    # Count by type
    dev_count = sum(1 for e in entries if e["profile_type"] == "desarrollo")
    infra_count = sum(1 for e in entries if e["profile_type"] == "infraestructura")
    
    return render_template("dashboard.html", {
        "request": request,
        "profile": master_profile,
        "entries": entries,
        "total_profiles": len(entries),
        "dev_count": dev_count,
        "infra_count": infra_count
    })


@app.get("/api/profile")
async def get_profile():
    if not master_profile:
        raise HTTPException(404, "Perfil maestro no configurado")
    return master_profile.model_dump(mode="json")


@app.post("/api/profile")
async def update_profile(profile_data: dict):
    global master_profile
    try:
        master_profile = MasterProfile(**profile_data)
        save_master_profile(master_profile)
        similarity_engine.fit_master_profile(master_profile)
        return {"success": True, "message": "Perfil actualizado"}
    except Exception as e:
        raise HTTPException(400, f"Error validando perfil: {e}")


@app.get("/api/offers/current")
async def get_current_offer():
    offer_path = DATA_DIR / "job_offer.txt"
    if offer_path.exists():
        text = offer_path.read_text(encoding="utf-8")
        return {"text": text}
    return {"text": ""}


@app.post("/api/offers/current")
async def save_current_offer(offer: JobOfferInput):
    offer_path = DATA_DIR / "job_offer.txt"
    text = f"{offer.title}\nEmpresa: {offer.company}\n\n{offer.description}"
    if offer.requirements:
        text += f"\n\nRequisitos:\n{offer.requirements}"
    if offer.responsibilities:
        text += f"\n\nResponsabilidades:\n{offer.responsibilities}"
    text += f"\n\nUbicación: {offer.location}"
    text += f"\nModalidad: {offer.modality}"
    text += f"\nTipo: {offer.employment_type}"
    if offer.seniority:
        text += f"\nSeniority: {offer.seniority}"
    if offer.salary_range:
        text += f"\nSalario: {offer.salary_range}"
    if offer.technologies:
        text += f"\nTecnologías: {', '.join(offer.technologies)}"
    if offer.nice_to_have:
        text += f"\nNice to have: {', '.join(offer.nice_to_have)}"
    
    offer_path.write_text(text, encoding="utf-8")
    return {"success": True, "message": "Oferta guardada"}


@app.post("/api/analyze")
async def analyze_offer():
    if not master_profile:
        raise HTTPException(400, "Perfil maestro no configurado")
    
    offer_path = DATA_DIR / "job_offer.txt"
    if not offer_path.exists():
        raise HTTPException(400, "No hay oferta en data/job_offer.txt")
    
    text = offer_path.read_text(encoding="utf-8")
    lines = text.strip().split('\n')
    title = lines[0] if lines else "Sin título"
    company = "Empresa no especificada"
    for line in lines[1:6]:
        if line.lower().startswith(("empresa:", "company:")):
            company = line.split(":", 1)[1].strip()
            break
    
    offer = JobOffer(
        title=title,
        company=company,
        description=text,
        requirements="",
        responsibilities="",
        location="",
        scraped_at=master_profile.updated_at.__class__.today()
    )
    
    similarity = similarity_engine.compute_similarity(master_profile, offer)
    matched, missing = similarity_engine.get_matched_keywords(master_profile, offer)
    cached = similarity_engine.is_similar_cached(profile_index, offer, master_profile)
    
    return {
        "title": offer.title,
        "company": offer.company,
        "similarity": similarity,
        "matched_keywords": matched[:30],
        "missing_keywords": missing[:30],
        "matched_count": len(matched),
        "missing_count": len(missing),
        "has_cached": cached is not None,
        "cached_id": cached.id if cached else None
    }


@app.post("/api/generate")
async def generate_profile(background_tasks: BackgroundTasks, req: GenerateRequest | None = None):
    if req is None:
        req = GenerateRequest()
    use_cached = req.use_cached
    photo_enabled = req.photo_enabled
    lang = req.lang if req.lang in ("es", "en") else "es"

    if not master_profile:
        raise HTTPException(400, "Perfil maestro no configurado")

    offer_path = DATA_DIR / "job_offer.txt"
    if not offer_path.exists():
        raise HTTPException(400, "No hay oferta en data/job_offer.txt")

    try:
        text = offer_path.read_text(encoding="utf-8")
        lines = text.strip().split('\n')
        title = lines[0] if lines else "Sin título"
        company = "Empresa no especificada"
        for line in lines[1:6]:
            if line.lower().startswith(("empresa:", "company:")):
                company = line.split(":", 1)[1].strip()
                break

        offer = JobOffer(
            title=title,
            company=company,
            description=text,
            requirements="",
            responsibilities="",
            location="",
            scraped_at=master_profile.updated_at.__class__.today()
        )

        similarity = similarity_engine.compute_similarity(master_profile, offer)
        matched, missing = similarity_engine.get_matched_keywords(master_profile, offer)

        if use_cached:
            cached = similarity_engine.is_similar_cached(profile_index, offer, master_profile)
            if cached:
                preview_path = renderer.render_preview(cached, photo_enabled=photo_enabled)
                pdf_path = renderer.render_pdf(cached, photo_enabled=photo_enabled)
                return {
                    "success": True,
                    "cached": True,
                    "id": cached.id,
                    "preview_url": f"/output/preview_{cached.id}.html",
                    "pdf_url": f"/output/{pdf_path.name}"
                }

        # Use the adapter for proper profile adaptation (bilingual)
        generated = create_adapted_profile(
            master=master_profile,
            offer=offer,
            similarity_score=similarity,
            matched_keywords=matched,
            missing_keywords=missing,
            photo_enabled=photo_enabled,
            lang=lang,
        )

        profile_path = renderer.save_profile_json(generated)

        preview_path = renderer.render_preview(generated, photo_enabled=photo_enabled)
        pdf_path = renderer.render_pdf(generated, photo_enabled=photo_enabled)

        entry = ProfileIndexEntry(
            id=generated.id,
            job_title=offer.title,
            company=offer.company,
            similarity_score=similarity,
            created_at=master_profile.updated_at.__class__.today(),
            profile_path=str(profile_path),
            keywords_hash=similarity_engine.compute_keywords_hash_for_offer(offer),
            master_version=master_profile.version
        )
        profile_index.add_entry(entry)
        save_index()

        return {
            "success": True,
            "cached": False,
            "id": generated.id,
            "lang": lang,
            "similarity": similarity,
            "preview_url": f"/output/preview_{generated.id}.html",
            "pdf_url": f"/output/{pdf_path.name}",
            "matched_keywords": matched[:20],
            "missing_keywords": missing[:20]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error generando CV: {e}")


@app.get("/api/profiles/{profile_id}")
async def get_profile_detail(profile_id: str):
    generated = renderer.load_profile_json(profile_id)
    if not generated:
        raise HTTPException(404, "Perfil no encontrado")
    return generated.model_dump(mode="json")


@app.get("/api/profiles/{profile_id}/preview")
async def preview_profile(profile_id: str, photo_enabled: bool = True, lang: str | None = None):
    generated = renderer.load_profile_json(profile_id)
    if not generated:
        raise HTTPException(404, "Perfil no encontrado")

    preview_path = renderer.render_preview(generated, photo_enabled=photo_enabled, lang=lang)
    return FileResponse(preview_path, media_type="text/html")


@app.get("/api/profiles/{profile_id}/preview-pdf")
async def preview_pdf(profile_id: str, photo_enabled: bool = True, lang: str | None = None):
    """Real PDF preview generated with WeasyPrint - shows actual @page margins."""
    generated = renderer.load_profile_json(profile_id)
    if not generated:
        raise HTTPException(404, "Perfil no encontrado")

    preview_path = renderer.render_pdf_preview(generated, photo_enabled=photo_enabled, lang=lang)
    return FileResponse(preview_path, media_type="application/pdf")


@app.get("/api/profiles/{profile_id}/pdf")
async def download_pdf(profile_id: str, photo_enabled: bool = True, lang: str | None = None):
    generated = renderer.load_profile_json(profile_id)
    if not generated:
        raise HTTPException(404, "Perfil no encontrado")

    pdf_path = renderer.render_pdf(generated, photo_enabled=photo_enabled, lang=lang)
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=pdf_path.name
    )


@app.delete("/api/profiles/{profile_id}")
async def delete_profile(profile_id: str):
    global profile_index
    
    profile_path = PROFILES_DIR / f"{profile_id}.json"
    if profile_path.exists():
        profile_path.unlink()
    
    profile_index.entries = [e for e in profile_index.entries if e.id != profile_id]
    save_index()
    
    # Clean up output files
    for ext in [".html", ".pdf"]:
        for f in OUTPUT_DIR.glob(f"*{profile_id}{ext}"):
            f.unlink(missing_ok=True)
    
    return {"success": True, "message": "Perfil eliminado"}


@app.post("/api/upload-photo")
async def upload_photo(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "El archivo debe ser una imagen")
    
    # Keep original extension
    ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
        ext = '.jpg'
    
    photo_path = ASSETS_DIR / f"foto{ext}"
    with open(photo_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Remove other foto.* files
    for existing in ASSETS_DIR.glob("foto.*"):
        if existing != photo_path:
            existing.unlink(missing_ok=True)
    
    if master_profile:
        master_profile.photo_path = photo_path.name
        save_master_profile(master_profile)
    
    return {"success": True, "message": "Foto subida correctamente", "path": str(photo_path)}


@app.post("/api/auto-generate")
async def auto_generate(req: GenerateRequest | None = None):
    """
    One-click: analyze current offer + generate CV + return preview/PDF URLs.
    Expects offer to be already saved in data/job_offer.txt
    """
    if req is None:
        req = GenerateRequest()
    photo_enabled = req.photo_enabled
    lang = req.lang if req.lang in ("es", "en") else "es"

    if not master_profile:
        raise HTTPException(400, "Perfil maestro no configurado")

    offer_path = DATA_DIR / "job_offer.txt"
    if not offer_path.exists():
        raise HTTPException(400, "No hay oferta en data/job_offer.txt")

    try:
        text = offer_path.read_text(encoding="utf-8")
        lines = text.strip().split('\n')
        title = lines[0] if lines else "Sin título"
        company = "Empresa no especificada"
        for line in lines[1:6]:
            if line.lower().startswith(("empresa:", "company:")):
                company = line.split(":", 1)[1].strip()
                break

        offer = JobOffer(
            title=title,
            company=company,
            description=text,
            requirements="",
            responsibilities="",
            location="",
            scraped_at=master_profile.updated_at.__class__.today()
        )

        # Check cache first
        similarity = similarity_engine.compute_similarity(master_profile, offer)
        matched, missing = similarity_engine.get_matched_keywords(master_profile, offer)
        cached = similarity_engine.is_similar_cached(profile_index, offer, master_profile)

        if cached:
            preview_path = renderer.render_preview(cached, photo_enabled=photo_enabled)
            pdf_path = renderer.render_pdf(cached, photo_enabled=photo_enabled)
            return {
                "success": True,
                "cached": True,
                "id": cached.id,
                "lang": getattr(cached, "lang", "es"),
                "similarity": similarity,
                "preview_url": f"/output/preview_{cached.id}.html",
                "pdf_url": f"/output/{pdf_path.name}",
                "matched_keywords": matched[:20],
                "missing_keywords": missing[:20],
                "message": f"Usado perfil en caché (similitud: {similarity:.1%})"
            }

        # Generate new
        generated = create_adapted_profile(
            master=master_profile,
            offer=offer,
            similarity_score=similarity,
            matched_keywords=matched,
            missing_keywords=missing,
            photo_enabled=photo_enabled,
            lang=lang,
        )

        profile_path = renderer.save_profile_json(generated)
        preview_path = renderer.render_preview(generated, photo_enabled=photo_enabled)
        pdf_path = renderer.render_pdf(generated, photo_enabled=photo_enabled)

        entry = ProfileIndexEntry(
            id=generated.id,
            job_title=offer.title,
            company=offer.company,
            similarity_score=similarity,
            created_at=master_profile.updated_at.__class__.today(),
            profile_path=str(profile_path),
            keywords_hash=similarity_engine.compute_keywords_hash_for_offer(offer),
            master_version=master_profile.version
        )
        profile_index.add_entry(entry)
        save_index()

        return {
            "success": True,
            "cached": False,
            "id": generated.id,
            "lang": lang,
            "similarity": similarity,
            "preview_url": f"/output/preview_{generated.id}.html",
            "pdf_url": f"/output/{pdf_path.name}",
            "matched_keywords": matched[:20],
            "missing_keywords": missing[:20],
            "message": f"CV generado (similitud: {similarity:.1%}, lang: {lang.upper()})"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error generando CV: {e}")


class ProfilesQueryParams(BaseModel):
    search: str = ""
    type_filter: str = ""
    similarity_filter: str = ""
    seniority_filter: str = ""
    active_chips: list[str] = []
    page: int = 1
    page_size: int = 20


@app.get("/api/profiles")
async def get_profiles(
    search: str = "",
    type_filter: str = "",
    similarity_filter: str = "",
    seniority_filter: str = "",
    active_chips: str = "",
    page: int = 1,
    page_size: int = 20
):
    """Get profiles with filtering and pagination."""
    chips = active_chips.split(",") if active_chips else []
    
    entries = []
    for entry in profile_index.entries:
        profile_path = Path(entry.profile_path)
        exists = profile_path.exists()
        
        profile_type = "otro"
        matched_keywords = []
        missing_keywords = []
        seniority = ""
        
        if exists:
            try:
                generated = renderer.load_profile_json(entry.id)
                if generated:
                    profile_type = detect_profile_type(entry.job_title, entry.company, generated.profile_data.summary)
                    matched_keywords = generated.matched_keywords
                    missing_keywords = generated.missing_keywords
                    seniority = generated.profile_data.target_seniority.value if hasattr(generated.profile_data.target_seniority, 'value') else str(generated.profile_data.target_seniority)
            except Exception:
                pass
        
        from_cache = entry.similarity_score >= 0.75
        
        entries.append({
            "id": entry.id,
            "job_title": entry.job_title,
            "company": entry.company,
            "similarity_score": entry.similarity_score,
            "created_at": str(entry.created_at),
            "exists": exists,
            "has_pdf": (OUTPUT_DIR / f"CV_{master_profile.full_name.replace(' ', '_')}_{entry.id}.pdf").exists() if master_profile else False,
            "profile_type": profile_type,
            "profile_type_label": TYPE_LABELS.get(profile_type, TYPE_LABELS["otro"]),
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
            "seniority": seniority,
            "from_cache": from_cache
        })
    
    # Apply filters
    search_lower = search.lower()
    
    def matches_filters(e):
        # Search filter
        if search_lower:
            text = (e["job_title"] + " " + e["company"] + " " + " ".join(e.get("matched_keywords", [])) + " " + " ".join(e.get("missing_keywords", []))).lower()
            if search_lower not in text:
                return False
        
        # Type filter (from select)
        if type_filter and e["profile_type"] != type_filter:
            return False
        
        # Type filter (from chips)
        if chips and e["profile_type"] not in chips:
            return False
        
        # Similarity filter
        if similarity_filter:
            if similarity_filter == "high" and e["similarity_score"] < 0.7:
                return False
            if similarity_filter == "medium" and (e["similarity_score"] < 0.4 or e["similarity_score"] >= 0.7):
                return False
            if similarity_filter == "low" and e["similarity_score"] >= 0.4:
                return False
        
        # Seniority filter
        if seniority_filter and e["seniority"] != seniority_filter:
            return False
        
        return True
    
    filtered = [e for e in entries if matches_filters(e)]
    
    # Pagination
    total = len(filtered)
    total_pages = (total + page_size - 1) // page_size
    start = (page - 1) * page_size
    end = start + page_size
    page_entries = filtered[start:end]
    
    # Count by type for stats
    dev_count = sum(1 for e in entries if e["profile_type"] == "desarrollo")
    infra_count = sum(1 for e in entries if e["profile_type"] == "infraestructura")
    
    return {
        "entries": page_entries,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "dev_count": dev_count,
        "infra_count": infra_count
    }


@app.get("/api/job-search")
async def api_job_search(
    q: str = "",
    profile_id: str = "",
    profile_type: str = "",
    location: str = "Mendoza",
    period_days: int = 30,
    sources: str = "computrabajo,getonboard,linkedin",
    page: int = 1,
    page_size: int = 10,
):
    """Live job search (scraping) based on profile/query. Sources: computrabajo,getonboard,linkedin."""
    if not master_profile:
        # still allow search with query
        profile_data = None
    else:
        profile_data = master_profile.model_dump(mode="json")

    # If a specific generated profile is selected, use its adapted data for query hints
    selected_profile = None
    if profile_id:
        generated = renderer.load_profile_json(profile_id)
        if generated:
            selected_profile = generated.profile_data.model_dump(mode="json")
            profile_data = selected_profile

    # If profile_type selected but no specific profile, build query hint from master + type
    query = (q or "").strip()
    if not query and selected_profile:
        query = (selected_profile.get("headline") or "")
        skills = selected_profile.get("skills") or []
        names = [s.get("name") for s in skills if isinstance(s, dict) and s.get("name")]
        if names:
            query = (query + " " + " ".join(names[:3])).strip()
    if not query and profile_type and master_profile:
        # map type to query hint
        type_queries = {
            "desarrollo": "desarrollador full stack",
            "infraestructura": "devops infraestructura sistemas",
            "datos": "datos data analyst",
            "seguridad": "ciberseguridad seguridad sistemas",
            "qa": "qa testing",
            "mobile": "mobile desarrollador",
        }
        query = type_queries.get(profile_type, profile_type)
    if not query and profile_data:
        query = (profile_data.get("headline") or "sistemas")[:80]

    src_list = [s.strip() for s in (sources or "").split(",") if s.strip()]
    if not src_list:
        src_list = ["computrabajo", "getonboard", "linkedin"]

    result = search_jobs(
        profile=profile_data,
        query=query,
        location=location or "Mendoza",
        period_days=period_days,
        sources=src_list,
        page=page,
        page_size=page_size,
    )
    # attach profile options for UI convenience
    prof_options = []
    for e in profile_index.entries:
        prof_options.append({"id": e.id, "label": f"{e.job_title} ({e.company})", "type": ""})
    result["profile_options"] = prof_options
    result["profile_types"] = [
        {"value": "desarrollo", "label": "Desarrollo"},
        {"value": "infraestructura", "label": "Infraestructura / DevOps"},
        {"value": "datos", "label": "Datos / IA"},
        {"value": "seguridad", "label": "Seguridad"},
        {"value": "qa", "label": "QA / Testing"},
        {"value": "mobile", "label": "Mobile"},
        {"value": "otro", "label": "Otro"},
    ]
    return result


@app.get("/api/jobs")
async def get_jobs(
    search: str = "",
    profile: str = "",
    modality: str = "",
    location: str = "",
    page: int = 1,
    page_size: int = 15
):
    """Job discovery list (real postings) with filtering and pagination."""
    jobs_path = DATA_DIR / "jobs.json"
    if not jobs_path.exists():
        return {"entries": [], "total": 0, "page": page, "page_size": page_size, "total_pages": 0, "profiles": [], "modalities": [], "locations": []}
    try:
        jobs = json.loads(jobs_path.read_text(encoding="utf-8"))
    except Exception:
        jobs = []

    search_lower = search.lower().strip()
    def matches(j):
        if search_lower:
            text = (j.get("title","") + " " + j.get("company","") + " " + j.get("location","")).lower()
            if search_lower not in text:
                return False
        if profile and j.get("profile") != profile:
            return False
        if modality and j.get("modality") != modality:
            return False
        if location and location.lower() not in j.get("location","").lower():
            return False
        return True

    filtered = [j for j in jobs if matches(j)]
    total = len(filtered)
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 1
    start = (page - 1) * page_size
    end = start + page_size
    page_entries = filtered[start:end]

    profiles = sorted({j.get("profile","") for j in jobs if j.get("profile")})
    modalities = sorted({j.get("modality","") for j in jobs if j.get("modality")})
    locations = sorted({j.get("location","") for j in jobs if j.get("location")})

    return {
        "entries": page_entries,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "profiles": profiles,
        "modalities": modalities,
        "locations": locations
    }


@app.post("/api/clean-cache")
async def clean_cache(older_than_days: Optional[int] = None, all: bool = False):
    global profile_index
    
    if all:
        for entry in profile_index.entries:
            Path(entry.profile_path).unlink(missing_ok=True)
        profile_index.entries.clear()
    elif older_than_days:
        from datetime import date, timedelta
        cutoff = date.today() - timedelta(days=older_than_days)
        kept = []
        for entry in profile_index.entries:
            if entry.created_at < cutoff:
                Path(entry.profile_path).unlink(missing_ok=True)
            else:
                kept.append(entry)
        profile_index.entries = kept
    else:
        raise HTTPException(400, "Especifica older_than_days o all=true")
    
    save_index()
    
    # Clean output files
    for f in OUTPUT_DIR.glob("*"):
        if f.is_file():
            f.unlink()
    
    return {"success": True, "message": "Caché limpiado"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)