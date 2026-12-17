import argparse
import sys
from datetime import date
from pathlib import Path

from .schema import (
    MasterProfile, JobOffer, GeneratedProfile, ProfileIndex, ProfileIndexEntry,
    ContactInfo, Skill, SkillCategory, Experience, EmploymentType,
    WorkModality, Education, Certification, Project, Language, SeniorityLevel
)
from .similarity import SimilarityEngine, create_generated_profile
from .renderer import create_renderer, CVRenderer
from .adapter import create_adapted_profile
from .i18n import normalize_lang


class CamalJobsCLI:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.data_dir = base_dir / "data"
        self.renderer = create_renderer(base_dir)
        self.similarity_engine = SimilarityEngine()
        self.index_path = base_dir / "profiles" / "index.json"

        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load_master_profile(self) -> MasterProfile:
        profile_path = self.data_dir / "master_profile.json"
        if not profile_path.exists():
            raise FileNotFoundError(
                f"Master profile not found at {profile_path}. "
                "Run 'camaljobs init' to create a template."
            )
        data = profile_path.read_text(encoding="utf-8")
        return MasterProfile.model_validate_json(data)

    def save_master_profile(self, profile: MasterProfile) -> None:
        profile_path = self.data_dir / "master_profile.json"
        profile.updated_at = date.today()
        profile_path.write_text(profile.model_dump_json(indent=2, ensure_ascii=False), encoding="utf-8")

    def load_job_offer(self) -> JobOffer:
        offer_path = self.data_dir / "job_offer.txt"
        if not offer_path.exists():
            raise FileNotFoundError(
                f"Job offer not found at {offer_path}. "
                "Paste the job offer text into this file."
            )
        text = offer_path.read_text(encoding="utf-8")
        return self._parse_job_offer(text)

    def _parse_job_offer(self, text: str) -> JobOffer:
        lines = [l.strip() for l in text.strip().split('\n')]
        company = "Empresa no especificada"
        title = "Posición no especificada"

        company_idx = None
        for i, line in enumerate(lines):
            low = line.lower()
            if low.startswith(("empresa:", "company:", "compañía:")):
                company = line.split(":", 1)[1].strip()
                company_idx = i
                break

        # Título: primera línea no vacía que no sea la de empresa
        for i, line in enumerate(lines):
            if not line:
                continue
            if i == company_idx:
                continue
            title = line
            break

        return JobOffer(
            title=title,
            company=company,
            description=text,
            requirements="",
            responsibilities="",
            scraped_at=date.today()
        )

    def load_index(self) -> ProfileIndex:
        return self.renderer.load_index(self.index_path)

    def save_index(self, index: ProfileIndex) -> None:
        self.renderer.save_index(index, self.index_path)

    def cmd_init(self, args: argparse.Namespace) -> int:
        profile_path = self.data_dir / "master_profile.json"
        if profile_path.exists() and not args.force:
            print(f"⚠️  Master profile already exists at {profile_path}")
            print("   Use --force to overwrite")
            return 1

        template = self._create_master_template()
        self.save_master_profile(template)
        print(f"✅ Master profile template created at {profile_path}")
        print("   Edit this file with your information.")
        return 0

    def _create_master_template(self) -> MasterProfile:
        return MasterProfile(
            version="1.0.0",
            full_name="Tu Nombre Completo",
            headline="Senior Python Developer | Cloud & DevOps | Team Lead",
            summary=(
                "Desarrollador Senior con 8+ años de experiencia construyendo sistemas "
                "escalables en Python, AWS y Kubernetes. Especialista en arquitecturas "
                "de microservicios, pipelines CI/CD y optimización de rendimiento. "
                "Liderazgo técnico de equipos de 5-8 personas, mentoría y code review. "
                "Apasionado por la calidad del código, testing automatizado y cultura DevOps."
            ),
            contact=ContactInfo(
                email="tu.email@ejemplo.com",
                phone="+34 600 000 000",
                linkedin="https://linkedin.com/in/tuusuario",
                github="https://github.com/tuusuario",
                portfolio="https://tuportfolio.dev",
                location="Madrid, España"
            ),
            photo_path="foto.jpg",
            skills=[
                Skill(name="Python", category=SkillCategory.LANGUAGE, level=5, years_experience=8),
                Skill(name="TypeScript", category=SkillCategory.LANGUAGE, level=4, years_experience=5),
                Skill(name="Go", category=SkillCategory.LANGUAGE, level=3, years_experience=2),
                Skill(name="SQL", category=SkillCategory.LANGUAGE, level=5, years_experience=8),
                Skill(name="Django", category=SkillCategory.FRAMEWORK, level=5, years_experience=6),
                Skill(name="FastAPI", category=SkillCategory.FRAMEWORK, level=5, years_experience=4),
                Skill(name="React", category=SkillCategory.FRAMEWORK, level=4, years_experience=5),
                Skill(name="PostgreSQL", category=SkillCategory.DATABASE, level=5, years_experience=7),
                Skill(name="Redis", category=SkillCategory.DATABASE, level=4, years_experience=4),
                Skill(name="MongoDB", category=SkillCategory.DATABASE, level=3, years_experience=2),
                Skill(name="AWS", category=SkillCategory.CLOUD, level=5, years_experience=6),
                Skill(name="Docker", category=SkillCategory.CLOUD, level=5, years_experience=6),
                Skill(name="Kubernetes", category=SkillCategory.CLOUD, level=4, years_experience=4),
                Skill(name="Terraform", category=SkillCategory.CLOUD, level=4, years_experience=3),
                Skill(name="GitLab CI/CD", category=SkillCategory.CLOUD, level=5, years_experience=5),
                Skill(name="Git", category=SkillCategory.TOOL, level=5, years_experience=10),
                Skill(name="Linux", category=SkillCategory.TOOL, level=5, years_experience=10),
                Skill(name="Scrum/Kanban", category=SkillCategory.METHODOLOGY, level=5, years_experience=6),
                Skill(name="TDD/BDD", category=SkillCategory.METHODOLOGY, level=4, years_experience=5),
                Skill(name="Liderazgo técnico", category=SkillCategory.SOFT, level=5, years_experience=4),
                Skill(name="Comunicación", category=SkillCategory.SOFT, level=5, years_experience=10),
            ],
            experience=[
                Experience(
                    company="TechCorp Solutions",
                    role="Senior Python Developer / Tech Lead",
                    start_date=date(2021, 3, 1),
                    current=True,
                    description=(
                        "Liderazgo técnico de equipo de 6 desarrolladores. Arquitectura y desarrollo "
                        "de plataforma SaaS B2B con microservicios en Python/FastAPI, PostgreSQL, "
                        "Redis y Kubernetes en AWS. Implementación de CI/CD con GitLab, testing "
                        "automatizado (pytest, contract testing) y observabilidad (Prometheus, Grafana, ELK)."
                    ),
                    achievements=[
                        "Reducí latencia P99 de API de 800ms a 120ms optimizando queries y caching",
                        "Migración exitosa de monolito a microservicios (0 downtime, 3 meses)",
                        "Implementé platform engineering: plantillas de servicios, CI/CD compartido, docs",
                        "Mentoría a 4 developers junior/semi-senior; 2 promociones en 18 meses",
                        "Ahorro 40% costes AWS mediante right-sizing, spot instances y S3 lifecycle"
                    ],
                    technologies=[
                        "Python", "FastAPI", "PostgreSQL", "Redis", "Kubernetes", "AWS",
                        "Docker", "Terraform", "GitLab CI", "Prometheus", "Grafana", "ELK"
                    ],
                    employment_type=EmploymentType.FULL_TIME,
                    modality=WorkModality.HYBRID,
                    location="Madrid, España"
                ),
                Experience(
                    company="StartupXYZ",
                    role="Backend Developer",
                    start_date=date(2018, 6, 1),
                    end_date=date(2021, 2, 28),
                    current=False,
                    description=(
                        "Desarrollo full-stack de producto EdTech con Django/DRF, React, PostgreSQL. "
                        "Diseño de APIs REST y GraphQL, sistema de pagos, notificaciones push, "
                        "analytics en tiempo real. Deployment en AWS ECS con Terraform."
                    ),
                    achievements=[
                        "Escalé plataforma de 10K a 500K usuarios activos mensuales",
                        "Diseñé arquitectura event-driven con Kafka para procesamiento asíncrono",
                        "Automatización de deployments: de 2h manuales a 10min automatizados",
                        "Introduje testing automatizado (cobertura 85%+), reduje bugs en producción 70%"
                    ],
                    technologies=[
                        "Python", "Django", "DRF", "React", "PostgreSQL", "Kafka",
                        "AWS ECS", "Terraform", "GitHub Actions", "Celery", "Redis"
                    ],
                    employment_type=EmploymentType.FULL_TIME,
                    modality=WorkModality.REMOTE,
                    location="Remoto"
                ),
                Experience(
                    company="Consultora Digital",
                    role="Full Stack Developer",
                    start_date=date(2015, 9, 1),
                    end_date=date(2018, 5, 31),
                    current=False,
                    description=(
                        "Desarrollo de proyectos variados para clientes enterprise: banca, retail, logística. "
                        "Stack principal: Python/Django, JavaScript/Vue, PostgreSQL, Docker. "
                        "Metodologías ágiles, code review, pair programming."
                    ),
                    achievements=[
                        "Entregué 12+ proyectos en plazo y presupuesto",
                        "Migración legacy PHP a Python/Django para cliente bancario (PCI-DSS)",
                        "Implementé CI/CD y testing en 5 proyectos legacy sin pipeline"
                    ],
                    technologies=[
                        "Python", "Django", "Vue.js", "PostgreSQL", "Docker", "Jenkins",
                        "JavaScript", "HTML/CSS", "Linux", "Nginx"
                    ],
                    employment_type=EmploymentType.FULL_TIME,
                    modality=WorkModality.ONSITE,
                    location="Barcelona, España"
                )
            ],
            education=[
                Education(
                    institution="Universidad Politécnica de Madrid",
                    degree="Máster en Ingeniería del Software",
                    field_of_study="Arquitectura de Sistemas Distribuidos",
                    start_date=date(2013, 9, 1),
                    end_date=date(2015, 6, 30),
                    gpa=3.8,
                    honors=["Mejor expediente", "Proyecto fin de máster: Sistemas tolerantes a fallos"]
                ),
                Education(
                    institution="Universidad de Barcelona",
                    degree="Grado en Ingeniería Informática",
                    field_of_study="Especialidad en Sistemas de Información",
                    start_date=date(2009, 9, 1),
                    end_date=date(2013, 6, 30),
                    gpa=3.6
                )
            ],
            certifications=[
                Certification(
                    name="AWS Certified Solutions Architect - Professional",
                    issuer="Amazon Web Services",
                    issue_date=date(2023, 3, 15),
                    expiry_date=date(2026, 3, 15),
                    credential_id="ABC123DEF456",
                    credential_url="https://aws.amazon.com/verification"
                ),
                Certification(
                    name="Certified Kubernetes Administrator (CKA)",
                    issuer="Linux Foundation",
                    issue_date=date(2022, 7, 20),
                    expiry_date=date(2025, 7, 20),
                    credential_id="CKA-789XYZ",
                    credential_url="https://www.cncf.io/certification/cka/"
                ),
                Certification(
                    name="Professional Scrum Master I (PSM I)",
                    issuer="Scrum.org",
                    issue_date=date(2021, 1, 10),
                    credential_id="PSM-456789",
                    credential_url="https://www.scrum.org/certificates"
                )
            ],
            projects=[
                Project(
                    name="OpenSource CLI Tool",
                    description="Herramienta CLI en Go para gestión de secretos en Kubernetes con cifrado local",
                    technologies=["Go", "Cobra", "Kubernetes", "Age encryption"],
                    url="https://github.com/tuusuario/secret-manager",
                    github="https://github.com/tuusuario/secret-manager",
                    highlights=["2.5k stars", "Usado en 3 empresas", "Mantenido activamente"]
                ),
                Project(
                    name="Real-time Analytics Platform",
                    description="Pipeline de datos en tiempo real con Kafka, Flink y ClickHouse para métricas de producto",
                    technologies=["Python", "Kafka", "Flink", "ClickHouse", "Grafana"],
                    github="https://github.com/tuusuario/analytics-pipeline",
                    highlights=["Procesa 1M events/min", "Latencia < 500ms end-to-end"]
                )
            ],
            languages=[
                Language(name="Español", level="Nativo"),
                Language(name="Inglés", level="C1", certified=True),
                Language(name="Francés", level="B2")
            ],
            target_roles=[
                "Senior Python Developer",
                "Tech Lead",
                "Engineering Manager",
                "Platform Engineer",
                "Backend Architect"
            ],
            target_seniority=SeniorityLevel.SENIOR,
            preferred_modality=WorkModality.HYBRID,
            salary_expectation="70-90K EUR + equity",
            availability="Preaviso 1 mes",
            willing_to_relocate=False
        )

    def cmd_check(self, args: argparse.Namespace) -> int:
        try:
            profile = self.load_master_profile()
            offer = self.load_job_offer()
        except FileNotFoundError as e:
            print(f"❌ {e}")
            return 1

        self.similarity_engine.fit_master_profile(profile)
        similarity = self.similarity_engine.compute_similarity(profile, offer)
        matched, missing = self.similarity_engine.get_matched_keywords(profile, offer)

        index = self.load_index()
        cached = self.similarity_engine.is_similar_cached(index, offer, profile)

        print("\n" + "=" * 60)
        print(f"📋 ANÁLISIS DE OFERTA: {offer.title}")
        print(f"🏢 Empresa: {offer.company}")
        print("=" * 60)
        print(f"\n🎯 Similitud con tu perfil: {similarity:.1%}")
        print(f"✅ Palabras clave coincidentes ({len(matched)}): {', '.join(matched[:15])}")
        if len(matched) > 15:
            print(f"   ... y {len(matched) - 15} más")
        print(f"❌ Palabras clave faltantes ({len(missing)}): {', '.join(missing[:10])}")
        if len(missing) > 10:
            print(f"   ... y {len(missing) - 10} más")

        if cached:
            print(f"\n💾 PERFIL EN CACHÉ ENCONTRADO")
            print(f"   ID: {cached.id}")
            print(f"   Similitud guardada: {cached.similarity_score:.1%}")
            print(f"   Creado: {cached.created_at}")
            print(f"   Archivo: {self.renderer.profiles_dir / f'{cached.id}.json'}")
            if args.use_cached:
                return self._generate_from_cached(cached, args)
        else:
            print(f"\n🆕 No hay perfil similar en caché (umbral: {self.similarity_engine.threshold:.0%})")

        if args.generate:
            return self._generate_new(profile, offer, similarity, matched, missing, args)

        print("\n💡 Usa --generate para crear un nuevo perfil adaptado")
        print("💡 Usa --use-cached para usar el perfil en caché (si existe)")
        return 0

    def _generate_new(
        self,
        profile: MasterProfile,
        offer: JobOffer,
        similarity: float,
        matched: list[str],
        missing: list[str],
        args: argparse.Namespace
    ) -> int:
        lang = normalize_lang(getattr(args, "lang", None) or getattr(profile, "lang", "es"))
        adaptation_notes = self._generate_adaptation_notes(offer, matched, missing)

        generated = None
        try:
            generated = create_adapted_profile(
                master=profile,
                offer=offer,
                similarity_score=similarity,
                matched_keywords=matched,
                missing_keywords=missing,
                photo_enabled=not args.no_photo,
                lang=lang,
            )
        except Exception as exc:
            print(f"⚠️  Error adaptando perfil, usando fallback: {exc}")
            generated = create_generated_profile(
                profile=profile,
                offer=offer,
                similarity_score=similarity,
                matched_keywords=matched,
                missing_keywords=missing,
                adaptation_notes=adaptation_notes,
                photo_enabled=not args.no_photo,
                lang=lang,
            )

        print(f"\n🔨 Generando perfil adaptado: {generated.id}")
        print(f"🌐 Idioma: {lang.upper()}")
        print(f"📝 Notas de adaptación: {generated.adaptation_notes[:100]}...")

        profile_path = self.renderer.save_profile_json(generated)
        print(f"✅ Perfil guardado: {profile_path}")

        preview_path = self.renderer.render_preview(generated, photo_enabled=not args.no_photo)
        print(f"👁️  Vista previa HTML: {preview_path}")

        if args.export_pdf:
            pdf_path = self.renderer.render_pdf(generated, photo_enabled=not args.no_photo)
            print(f"📄 PDF exportado: {pdf_path}")

        entry = ProfileIndexEntry(
            id=generated.id,
            job_title=offer.title,
            company=offer.company,
            similarity_score=similarity,
            created_at=date.today(),
            profile_path=str(profile_path),
            keywords_hash=self._compute_keywords_hash_for_offer(offer),
            master_version=profile.version
        )
        index = self.load_index()
        self.save_index(self.renderer.update_index(index, entry))
        print(f"📇 Índice actualizado")

        return 0

    def _generate_from_cached(self, cached: GeneratedProfile, args: argparse.Namespace) -> int:
        print(f"\n🔄 Usando perfil en caché: {cached.id}")

        preview_path = self.renderer.render_preview(cached, photo_enabled=not args.no_photo)
        print(f"👁️  Vista previa HTML: {preview_path}")

        if args.export_pdf:
            pdf_path = self.renderer.render_pdf(cached, photo_enabled=not args.no_photo)
            print(f"📄 PDF exportado: {pdf_path}")

        return 0

    def _compute_keywords_hash_for_offer(self, offer: JobOffer) -> str:
        from .similarity import extract_keywords, compute_keywords_hash
        offer_text = f"{offer.title} {offer.description} {offer.requirements}"
        return compute_keywords_hash(extract_keywords(offer_text))

    def _generate_adaptation_notes(
        self,
        offer: JobOffer,
        matched: list[str],
        missing: list[str]
    ) -> str:
        notes = []
        if missing:
            tech_missing = [m for m in missing if m in {
                "aws", "azure", "gcp", "kubernetes", "docker", "terraform",
                "react", "vue", "angular", "django", "fastapi", "spring",
                "postgresql", "mongodb", "redis", "kafka", "rabbitmq"
            }]
            if tech_missing:
                notes.append(f"Tecnologías a destacar o aprender: {', '.join(tech_missing[:5])}")
        if len(matched) > 10:
            notes.append(f"Fuerte coincidencia en {len(matched)} keywords clave del sector")
        if offer.seniority:
            notes.append(f"Nivel objetivo: {offer.seniority.value}")
        return " | ".join(notes) if notes else "Perfil base aplicado sin adaptaciones mayores"

    def cmd_list(self, args: argparse.Namespace) -> int:
        index = self.load_index()
        if not index.entries:
            print("📭 No hay perfiles generados en caché")
            return 0

        print(f"\n📇 Perfiles en caché ({len(index.entries)} total):\n")
        for i, entry in enumerate(index.entries, 1):
            print(f"  {i}. {entry.job_title} @ {entry.company}")
            print(f"     ID: {entry.id}")
            print(f"     Similitud: {entry.similarity_score:.1%} | Creado: {entry.created_at}")
            print(f"     Archivo: {entry.profile_path}")
            print()
        return 0

    def cmd_clean(self, args: argparse.Namespace) -> int:
        index = self.load_index()
        if not index.entries:
            print("📭 No hay perfiles para limpiar")
            return 0

        if args.all:
            for entry in index.entries:
                Path(entry.profile_path).unlink(missing_ok=True)
            index.entries.clear()
            self.save_index(index)
            print("🗑️  Todos los perfiles eliminados")
        elif args.older_than:
            from datetime import timedelta
            cutoff = date.today() - timedelta(days=args.older_than)
            removed = 0
            kept = []
            for entry in index.entries:
                if entry.created_at < cutoff:
                    Path(entry.profile_path).unlink(missing_ok=True)
                    removed += 1
                else:
                    kept.append(entry)
            index.entries = kept
            self.save_index(index)
            print(f"🗑️  Eliminados {removed} perfiles anteriores a {cutoff}")
        else:
            print("Especifica --all o --older-than <dias>")
            return 1
        return 0

    def cmd_preview(self, args: argparse.Namespace) -> int:
        index = self.load_index()
        entry = next((e for e in index.entries if e.id == args.id), None)
        if not entry:
            print(f"❌ Perfil no encontrado: {args.id}")
            return 1

        generated = self.renderer.load_profile_json(args.id)
        if not generated:
            print(f"❌ No se pudo cargar el perfil: {args.id}")
            return 1

        lang = normalize_lang(getattr(args, "lang", None)) if getattr(args, "lang", None) else None
        preview_path = self.renderer.render_preview(generated, photo_enabled=not args.no_photo, lang=lang)
        print(f"👁️  Vista previa: {preview_path}")

        if args.export_pdf:
            pdf_path = self.renderer.render_pdf(generated, photo_enabled=not args.no_photo, lang=lang)
            print(f"📄 PDF exportado: {pdf_path}")
        return 0

    def cmd_export(self, args: argparse.Namespace) -> int:
        index = self.load_index()
        entry = next((e for e in index.entries if e.id == args.id), None)
        if not entry:
            print(f"❌ Perfil no encontrado: {args.id}")
            return 1

        generated = self.renderer.load_profile_json(args.id)
        if not generated:
            print(f"❌ No se pudo cargar el perfil: {args.id}")
            return 1

        lang = normalize_lang(getattr(args, "lang", None)) if getattr(args, "lang", None) else None
        pdf_path = self.renderer.render_pdf(
            generated,
            photo_enabled=not args.no_photo,
            output_name=args.output,
            lang=lang,
        )
        print(f"📄 PDF exportado: {pdf_path}")
        return 0

    def cmd_validate(self, args: argparse.Namespace) -> int:
        try:
            profile = self.load_master_profile()
            print(f"✅ Perfil maestro válido (v{profile.version})")
            print(f"   Nombre: {profile.full_name}")
            print(f"   Headline: {profile.headline}")
            print(f"   Skills: {len(profile.skills)}")
            print(f"   Experiencia: {len(profile.experience)} puestos")
            print(f"   Educación: {len(profile.education)}")
            print(f"   Certificaciones: {len(profile.certifications)}")
            print(f"   Proyectos: {len(profile.projects)}")
            print(f"   Idiomas: {len(profile.languages)}")
            print(f"   Foto: {'Sí' if profile.photo_path else 'No'}")
            return 0
        except Exception as e:
            print(f"❌ Error validando perfil: {e}")
            return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="camaljobs",
        description="CamalJobs - Generador de CVs adaptados a ofertas laborales (ATS-friendly)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  camaljobs init                    # Crea plantilla de perfil maestro
  camaljobs validate                # Valida el perfil maestro
  camaljobs check                   # Analiza oferta vs perfil + caché
  camaljobs check --generate        # Analiza y genera perfil adaptado
  camaljobs check --generate --export-pdf  # Genera y exporta PDF
  camaljobs list                    # Lista perfiles en caché
  camaljobs preview <id>            # Vista previa HTML de perfil guardado
  camaljobs preview <id> --export-pdf      # Vista previa + PDF
  camaljobs export <id> -o cv.pdf   # Exporta solo PDF
  camaljobs clean --older-than 30   # Limpia perfiles > 30 días
  camaljobs clean --all             # Elimina todos los perfiles
        """
    )
    parser.add_argument(
        "-d", "--dir",
        type=Path,
        default=Path.cwd() / "cv-studio",
        help="Directorio base del proyecto (default: ./cv-studio)"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = subparsers.add_parser("init", help="Crear plantilla de perfil maestro")
    p_init.add_argument("--force", action="store_true", help="Sobrescribir si existe")

    # validate
    subparsers.add_parser("validate", help="Validar perfil maestro")

    # check
    p_check = subparsers.add_parser("check", help="Analizar oferta vs perfil y caché")
    p_check.add_argument("--generate", action="store_true", help="Generar perfil adaptado si no hay caché")
    p_check.add_argument("--use-cached", action="store_true", help="Usar perfil en caché si existe")
    p_check.add_argument("--export-pdf", action="store_true", help="Exportar PDF al generar")
    p_check.add_argument("--no-photo", action="store_true", help="No incluir foto en el CV")
    p_check.add_argument("--lang", choices=["es", "en"], default=None, help="Idioma del CV generado: es o en (default: perfil maestro o es)")

    # list
    subparsers.add_parser("list", help="Listar perfiles en caché")

    # preview
    p_preview = subparsers.add_parser("preview", help="Vista previa HTML de perfil guardado")
    p_preview.add_argument("id", help="ID del perfil")
    p_preview.add_argument("--export-pdf", action="store_true", help="También exportar PDF")
    p_preview.add_argument("--no-photo", action="store_true", help="No incluir foto")
    p_preview.add_argument("--lang", choices=["es", "en"], default=None, help="Renderizar en idioma es/en (default: idioma guardado)")

    # export
    p_export = subparsers.add_parser("export", help="Exportar PDF de perfil guardado")
    p_export.add_argument("id", help="ID del perfil")
    p_export.add_argument("-o", "--output", help="Nombre del archivo PDF de salida")
    p_export.add_argument("--no-photo", action="store_true", help="No incluir foto")
    p_export.add_argument("--lang", choices=["es", "en"], default=None, help="Exportar en idioma es/en (default: idioma guardado)")

    # clean
    p_clean = subparsers.add_parser("clean", help="Limpiar caché de perfiles")
    p_clean.add_argument("--all", action="store_true", help="Eliminar todos los perfiles")
    p_clean.add_argument("--older-than", type=int, help="Eliminar perfiles más antiguos que N días")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    base_dir = args.dir.resolve()
    if not base_dir.exists():
        print(f"❌ Directorio base no existe: {base_dir}")
        print("   Ejecuta 'camaljobs init' primero o usa --dir")
        return 1

    cli = CamalJobsCLI(base_dir)

    command_map = {
        "init": cli.cmd_init,
        "validate": cli.cmd_validate,
        "check": cli.cmd_check,
        "list": cli.cmd_list,
        "preview": cli.cmd_preview,
        "export": cli.cmd_export,
        "clean": cli.cmd_clean,
    }

    handler = command_map.get(args.command)
    if not handler:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())