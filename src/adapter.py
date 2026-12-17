"""Profile adaptation engine - adapts master profile to specific job offers honestly."""
from copy import deepcopy
from typing import Annotated

from .schema import (
    MasterProfile, GeneratedProfile, JobOffer, Skill, SkillCategory,
    Experience, Education, Certification, Project, Language
)


# Archetype definitions with role-specific adaptations
ARCHETYPES = {
    "fullstack": {
        "target_roles": [
            "Senior Full-Stack Developer",
            "Full-Stack Developer",
            "Tech Lead",
            "Desarrollador Full-Stack Senior"
        ],
        "headline_template": "Senior Full-Stack Developer | React, Next.js, TypeScript, Node.js, PostgreSQL",
        "summary_focus": [
            "desarrollo web full-stack",
            "React, Next.js, TypeScript, Node.js",
            "bases de datos relacionales y NoSQL",
            "arquitectura de microfrontends y micro-servicios",
            "mentoría y liderazgo técnico"
        ],
        "skill_priority": [
            "Frameworks", "Bases de datos", "Herramientas", "Metodologías"
        ],
        "experience_keywords": [
            "React", "Next.js", "Node.js", "TypeScript", "PostgreSQL",
            "JavaScript", "Frontend", "Backend", "API", "Full-Stack",
            "SaaS", "microfrontends", "micro-servicios"
        ]
    },
    "cybersecurity": {
        "target_roles": [
            "Analista de Seguridad Informática",
            "SOC Analyst",
            "Cybersecurity Analyst",
            "Threat Hunter",
            "Security Engineer"
        ],
        "headline_template": "Cybersecurity Analyst | SOC, SIEM, Threat Hunting, Python, Redes",
        "summary_focus": [
            "monitoreo y análisis de alertas en SIEM",
            "threat hunting y respuesta a incidentes",
            "análisis de vulnerabilidades y hardening",
            "redes TCP/IP, TLS/SSL, DNS, VPN",
            "scripting Python/Bash para automatización de seguridad"
        ],
        "skill_priority": [
            "Herramientas", "Metodologías", "Frameworks", "Bases de datos"
        ],
        "experience_keywords": [
            "Seguridad", "SIEM", "Wazuh", "Splunk", "Threat", "Incident",
            "Vulnerabilidad", "Hardening", "Red", "TCP/IP", "TLS", "SSL",
            "Python", "Bash", "Linux", "Docker", "Kubernetes", "Kali",
            "Burp Suite", "Nmap", "Wireshark", "MITRE", "OWASP",
            "SOC", "CyberSOC", "Analyst", "analista", "alertas", "monitoreo",
            "ciberseguridad", "24x7", "siem", "incidentes", "amenazas",
            "respuesta ante", "falsos positivos", "vulnerabilidad", "hardening"
        ]
    },
    "infrastructure": {
        "target_roles": [
            "Ingeniero de Infraestructura",
            "Network Engineer",
            "Platform Engineer",
            "DevOps Engineer",
            "SRE"
        ],
        "headline_template": "Ingeniero de Infraestructura y Redes | AWS, Kubernetes, Terraform, Cisco, Linux",
        "summary_focus": [
            "diseño e implementación de redes híbridas LAN/WAN/SD-WAN",
            "automatización de infraestructura con Terraform, Ansible",
            "cloud híbrida: AWS, Azure, GCP, VPC, Direct Connect",
            "observabilidad: Prometheus, Grafana, Loki, OpenTelemetry",
            "container orchestration: Docker, Kubernetes, CNI, eBPF"
        ],
        "skill_priority": [
            "Herramientas", "Metodologías", "Frameworks", "Bases de datos"
        ],
        "experience_keywords": [
            "Infraestructura", "Red", "AWS", "Azure", "GCP", "Kubernetes",
            "Docker", "Terraform", "Ansible", "Cisco", "Fortinet",
            "BGP", "OSPF", "VPC", "VPN", "Linux", "Windows Server",
            "Prometheus", "Grafana", "Zabbix", "CI/CD", "GitOps"
        ]
    },
    "teaching": {
        "target_roles": [
            "Docente de Programación",
            "Docente de Redes",
            "Docente de Ciberseguridad",
            "Profesor Universitario",
            "Instructor Técnico"
        ],
        "headline_template": "Docente de Programación, Redes y Ciberseguridad | Python, Cisco, Algoritmos, Metodologías Ágiles",
        "summary_focus": [
            "dictado de programación, algoritmos y estructuras de datos",
            "redes: TCP/IP, enrutamiento, switching, servicios de red",
            "ciberseguridad: fundamentos, criptografía, hardening, OWASP",
            "metodologías ágiles en educación: ABP, Flipped Classroom",
            "planificación curricular, evaluación, tutorías"
        ],
        "skill_priority": [
            "Metodologías", "Frameworks", "Herramientas", "Bases de datos"
        ],
        "experience_keywords": [
            "Docente", "Profesor", "Enseñanza", "Capacitación", "Curso",
            "Algoritmos", "Estructuras de Datos", "Redes", "Cisco",
            "Python", "JavaScript", "Linux", "Seguridad", "OWASP",
            "Currículo", "Evaluación", "Tutoría", "ABP", "Moodle"
        ]
    },
    "administration": {
        "target_roles": [
            "Analista de Operaciones IT",
            "Administrador de Sistemas",
            "Soporte IT Nivel 2/3",
            "IT Operations Analyst",
            "SysAdmin"
        ],
        "headline_template": "Analista de Operaciones IT | Windows Server, Linux, Active Directory, ITIL, Automatización",
        "summary_focus": [
            "administración de servidores Windows/Linux, Active Directory",
            "gestión de respaldos, disaster recovery, RTO/RPO",
            "soporte ITIL Nivel 2/3, mesa de ayuda, gestión de cambios",
            "automatización con PowerShell, Bash, Python, Ansible",
            "ERP/CRM: Flexxus, SAP, Odoo, gestión de licencias e inventario"
        ],
        "skill_priority": [
            "Herramientas", "Metodologías", "Frameworks", "Bases de datos"
        ],
        "experience_keywords": [
            "Administración", "Soporte", "ITIL", "Active Directory",
            "Windows Server", "Linux", "Backup", "Disaster Recovery",
            "Automatización", "PowerShell", "Bash", "Ansible",
            "ERP", "Flexxus", "SAP", "Odoo", "CMDB", "Licencias",
            "Proveedores", "Cloud", "AWS", "Azure", "Parcheo", "Hardening"
        ]
    },
    "devops": {
        "target_roles": [
            "DevOps Engineer",
            "Platform Engineer",
            "SRE",
            "Cloud Engineer"
        ],
        "headline_template": "DevOps / Platform Engineer | Kubernetes, Terraform, ArgoCD, GitOps, Observabilidad",
        "summary_focus": [
            "plataforma Kubernetes multi-cluster (EKS, GKE, on-prem)",
            "GitOps: ArgoCD, Flux, Helm, Kustomize, OPA/Gatekeeper",
            "CI/CD: GitHub Actions, GitLab CI, Tekton, Argo Workflows",
            "observabilidad full-stack: Prometheus, Grafana, Loki, Tempo, OpenTelemetry",
            "developer experience: Backstage, CLI tools, golden paths"
        ],
        "skill_priority": [
            "Herramientas", "Metodologías", "Frameworks", "Bases de datos"
        ],
        "experience_keywords": [
            "DevOps", "Kubernetes", "Docker", "Terraform", "Ansible",
            "CI/CD", "GitOps", "ArgoCD", "Flux", "Helm", "Prometheus",
            "Grafana", "Loki", "Tempo", "OpenTelemetry", "Vault",
            "GitHub Actions", "GitLab CI", "Argo Workflows", "EKS", "GKE",
            "Platform", "SRE", "Observabilidad", "Automatización"
        ]
    },
    "data_ia": {
        "target_roles": [
            "Data Engineer",
            "ML Engineer",
            "Data Scientist",
            "MLOps Engineer"
        ],
        "headline_template": "Data Engineer / ML Engineer | Python, Airflow, Spark, Kubernetes, MLOps, Snowflake",
        "summary_focus": [
            "data pipelines: Airflow, Dagster, dbt, Spark, Kafka",
            "data warehouse/lake: Snowflake, BigQuery, Delta Lake, Iceberg",
            "ML lifecycle: MLflow, Kubeflow, Feast, model serving, monitoring",
            "data quality: Great Expectations, Soda, data contracts, lineage",
            "MLOps: CI/CD para ML, drift detection, retraining, A/B testing"
        ],
        "skill_priority": [
            "Frameworks", "Bases de datos", "Herramientas", "Metodologías"
        ],
        "experience_keywords": [
            "Data", "Pipeline", "Airflow", "dbt", "Spark", "Kafka",
            "Snowflake", "BigQuery", "Redshift", "Delta Lake", "MLflow",
            "Kubeflow", "Feast", "Kubernetes", "Docker", "MLOps",
            "Great Expectations", "DataHub", "Feature Store", "Model Serving",
            "Python", "SQL", "Data Quality", "Governance"
        ]
    }
}


# English content mirror of ARCHETYPES (headline + summary focus points).
ARCHETYPES_EN = {
    "fullstack": {
        "headline_template": "Senior Full-Stack Developer | React, Next.js, TypeScript, Node.js, PostgreSQL",
        "summary_focus": [
            "full-stack web development",
            "React, Next.js, TypeScript, Node.js",
            "relational and NoSQL databases",
            "microfrontend and microservice architecture",
            "technical mentorship and leadership",
        ],
    },
    "cybersecurity": {
        "headline_template": "Cybersecurity Analyst | SOC, SIEM, Threat Hunting, Python, Networking",
        "summary_focus": [
            "SIEM alert monitoring and analysis",
            "threat hunting and incident response",
            "vulnerability assessment and hardening",
            "TCP/IP, TLS/SSL, DNS, VPN networking",
            "Python/Bash scripting for security automation",
        ],
    },
    "infrastructure": {
        "headline_template": "Infrastructure & Network Engineer | AWS, Kubernetes, Terraform, Cisco, Linux",
        "summary_focus": [
            "hybrid LAN/WAN/SD-WAN network design and implementation",
            "infrastructure automation with Terraform and Ansible",
            "hybrid cloud: AWS, Azure, GCP, VPC, Direct Connect",
            "observability: Prometheus, Grafana, Loki, OpenTelemetry",
            "container orchestration: Docker, Kubernetes, CNI, eBPF",
        ],
    },
    "teaching": {
        "headline_template": "Programming, Networking & Cybersecurity Instructor | Python, Cisco, Algorithms, Agile Methodologies",
        "summary_focus": [
            "teaching programming, algorithms and data structures",
            "networking: TCP/IP, routing, switching, network services",
            "cybersecurity: fundamentals, cryptography, hardening, OWASP",
            "agile methodologies in education: PBL, Flipped Classroom",
            "curriculum planning, assessment and tutoring",
        ],
    },
    "administration": {
        "headline_template": "IT Operations Analyst | Windows Server, Linux, Active Directory, ITIL, Automation",
        "summary_focus": [
            "Windows/Linux server administration and Active Directory",
            "backup management, disaster recovery, RTO/RPO",
            "ITIL Level 2/3 support, service desk, change management",
            "automation with PowerShell, Bash, Python and Ansible",
            "ERP/CRM: Flexxus, SAP, Odoo, license and inventory management",
        ],
    },
    "devops": {
        "headline_template": "DevOps / Platform Engineer | Kubernetes, Terraform, ArgoCD, GitOps, Observability",
        "summary_focus": [
            "multi-cluster Kubernetes platform (EKS, GKE, on-prem)",
            "GitOps: ArgoCD, Flux, Helm, Kustomize, OPA/Gatekeeper",
            "CI/CD: GitHub Actions, GitLab CI, Tekton, Argo Workflows",
            "full-stack observability: Prometheus, Grafana, Loki, Tempo, OpenTelemetry",
            "developer experience: Backstage, CLI tools, golden paths",
        ],
    },
    "data_ia": {
        "headline_template": "Data Engineer / ML Engineer | Python, Airflow, Spark, Kubernetes, MLOps, Snowflake",
        "summary_focus": [
            "data pipelines: Airflow, Dagster, dbt, Spark, Kafka",
            "data warehouse/lake: Snowflake, BigQuery, Delta Lake, Iceberg",
            "ML lifecycle: MLflow, Kubeflow, Feast, model serving, monitoring",
            "data quality: Great Expectations, Soda, data contracts, lineage",
            "MLOps: CI/CD for ML, drift detection, retraining, A/B testing",
        ],
    },
}


def detect_archetype(offer: JobOffer) -> str:
    """Detect which archetype best matches the job offer."""
    text = f"{offer.title} {offer.description} {offer.requirements} {offer.responsibilities}".lower()
    
    scores = {}
    for archetype, config in ARCHETYPES.items():
        score = sum(1 for kw in config["experience_keywords"] if kw.lower() in text)
        scores[archetype] = score
    
    return max(scores, key=scores.get) if scores else "fullstack"


def adapt_headline(profile: MasterProfile, archetype: str, offer: JobOffer | None = None, lang: str = "es") -> str:
    """Adapt headline to target role - always use archetype template."""
    if lang == "en":
        return ARCHETYPES_EN.get(archetype, ARCHETYPES_EN["fullstack"])["headline_template"]
    config = ARCHETYPES.get(archetype, ARCHETYPES["fullstack"])
    return config["headline_template"]


def adapt_summary(profile: MasterProfile, archetype: str, offer: JobOffer | None = None, lang: str = "es") -> str:
    """Adapt summary emphasizing relevant experience for the archetype."""
    if lang == "en":
        config = ARCHETYPES_EN.get(archetype, ARCHETYPES_EN["fullstack"])
        focus_points = config["summary_focus"]
        base = config["headline_template"].split("|")[0].strip()
        parts = [
            f"{base} with experience in {', '.join(focus_points[:3])}.",
            f"Specialist in {focus_points[3] if len(focus_points) > 3 else 'modern architectures'} "
            f"and {focus_points[4] if len(focus_points) > 4 else 'code quality'}.",
            f"Core stack: {', '.join([s.name for s in profile.skills[:5]])}.",
        ]
        return " ".join(parts)

    config = ARCHETYPES.get(archetype, ARCHETYPES["fullstack"])
    focus_points = config["summary_focus"]

    # Build summary from focus points + key achievements
    parts = [
        f"{profile.headline.split('|')[0].strip()} con experiencia en {', '.join(focus_points[:3])}.",
        f"Especialista en {focus_points[3] if len(focus_points) > 3 else 'arquitecturas modernas'} y {focus_points[4] if len(focus_points) > 4 else 'calidad de código'}.",
        f"Stack principal: {', '.join([s.name for s in profile.skills[:5]])}."
    ]

    return " ".join(parts)


def adapt_skills(profile: MasterProfile, archetype: str) -> list[Skill]:
    """Reorder skills by relevance to archetype."""
    config = ARCHETYPES[archetype]
    priority_categories = config["skill_priority"]
    
    # Group skills by category
    by_category = {}
    for skill in profile.skills:
        cat = skill.category.value
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(skill)
    
    # Sort categories by priority
    ordered_cats = priority_categories + [c for c in by_category.keys() if c not in priority_categories]
    
    # Rebuild skills list
    adapted = []
    for cat in ordered_cats:
        if cat in by_category:
            # Within category, sort by level desc
            adapted.extend(sorted(by_category[cat], key=lambda s: s.level, reverse=True))
    
    return adapted


def adapt_experience(profile: MasterProfile, archetype: str) -> list[Experience]:
    """Reorder bullets and technologies by relevance within each experience, maintaining chronological order."""
    config = ARCHETYPES[archetype]
    keywords = set(kw.lower() for kw in config["experience_keywords"])
    
    adapted_exps = []
    for exp in profile.experience:
        exp_copy = deepcopy(exp)
        
        # Score achievements by keyword relevance
        scored_achievements = []
        for ach in exp.achievements:
            score = sum(1 for kw in keywords if kw in ach.lower())
            scored_achievements.append((score, ach))
        
        # Sort by relevance (highest first) - only reorder bullets, not experiences
        scored_achievements.sort(key=lambda x: x[0], reverse=True)
        exp_copy.achievements = [ach for _, ach in scored_achievements]
        
        # Score technologies
        scored_techs = []
        for tech in exp.technologies:
            score = sum(1 for kw in keywords if kw.lower() in tech.lower())
            scored_techs.append((score, tech))
        scored_techs.sort(key=lambda x: x[0], reverse=True)
        exp_copy.technologies = [tech for _, tech in scored_techs]
        
        adapted_exps.append(exp_copy)
    
    # MAINTAIN CHRONOLOGICAL ORDER (most recent first) - DO NOT REORDER EXPERIENCES
    # The schema requires experience to be ordered by start_date descending
    return adapted_exps


def adapt_education(profile: MasterProfile, archetype: str) -> list[Education]:
    """Reorder education by relevance."""
    # For teaching, put teaching-related degrees first
    if archetype == "teaching":
        def edu_relevance(edu):
            text = f"{edu.degree} {edu.institution} {edu.field_of_study}".lower()
            teaching_kws = ["docente", "profesor", "educación", "pedagogía", "enseñanza"]
            return sum(1 for kw in teaching_kws if kw in text)
        return sorted(profile.education, key=edu_relevance, reverse=True)
    return profile.education


def adapt_certifications(profile: MasterProfile, archetype: str) -> list[Certification]:
    """Reorder certifications by relevance."""
    config = ARCHETYPES[archetype]
    keywords = set(kw.lower() for kw in config["experience_keywords"])
    
    def cert_relevance(cert):
        text = f"{cert.name} {cert.issuer}".lower()
        return sum(1 for kw in keywords if kw in text)
    
    return sorted(profile.certifications, key=cert_relevance, reverse=True)


def adapt_projects(profile: MasterProfile, archetype: str) -> list[Project]:
    """Reorder projects by relevance."""
    config = ARCHETYPES[archetype]
    keywords = set(kw.lower() for kw in config["experience_keywords"])
    
    def proj_relevance(proj):
        text = f"{proj.name} {proj.description} {' '.join(proj.technologies)}".lower()
        return sum(1 for kw in keywords if kw in text)
    
    return sorted(profile.projects, key=proj_relevance, reverse=True)


def adapt_languages(profile: MasterProfile, archetype: str) -> list[Language]:
    """Languages stay the same (no adaptation needed)."""
    return profile.languages


def create_adapted_profile(
    master: MasterProfile,
    offer: JobOffer,
    similarity_score: float,
    matched_keywords: list[str],
    missing_keywords: list[str],
    photo_enabled: bool = True,
    lang: str = "es"
) -> GeneratedProfile:
    """Create a fully adapted profile for a specific job offer."""

    # Detect archetype
    archetype = detect_archetype(offer)
    config = ARCHETYPES[archetype]

    # Create adapted version of master profile
    adapted = MasterProfile(
        version=master.version,
        updated_at=master.updated_at,
        lang=lang,
        full_name=master.full_name,
        headline=adapt_headline(master, archetype, offer, lang),
        summary=adapt_summary(master, archetype, offer, lang),
        contact=master.contact,
        photo_path=master.photo_path,
        skills=adapt_skills(master, archetype),
        experience=adapt_experience(master, archetype),
        education=adapt_education(master, archetype),
        certifications=adapt_certifications(master, archetype),
        projects=adapt_projects(master, archetype),
        languages=adapt_languages(master, archetype),
        target_roles=config["target_roles"],
        target_seniority=master.target_seniority,
        preferred_modality=master.preferred_modality,
        salary_expectation=master.salary_expectation,
        availability=master.availability,
        willing_to_relocate=master.willing_to_relocate
    )

    # Generate adaptation notes (localized)
    notes = _build_notes(archetype, config, adapted, missing_keywords, lang)

    return GeneratedProfile(
        id=f"{offer.company.lower().replace(' ', '-')[:20]}-{offer.title.lower().replace(' ', '-')[:20]}-{master.updated_at.isoformat().replace('-', '')}"[:64],
        master_profile_version=master.version,
        job_offer_hash=hashlib.sha256(f"{offer.title} {offer.description} {offer.requirements}".encode()).hexdigest()[:32],
        similarity_score=similarity_score,
        lang=lang,
        archetype=archetype,
        profile_data=adapted,
        matched_keywords=matched_keywords[:30],
        missing_keywords=missing_keywords[:20],
        adaptation_notes=notes,
        photo_enabled=photo_enabled
    )


def _build_notes(archetype: str, config: dict, adapted: MasterProfile, missing_keywords: list[str], lang: str) -> str:
    """Build localized adaptation notes."""
    from .i18n import category_label

    if lang == "en":
        priority = ", ".join(category_label(c, "en") for c in config["skill_priority"])
        gaps = ", ".join(missing_keywords[:5])
        return (
            f"[ARCHETYPE: {archetype.upper()}] "
            f"Headline tailored to: {adapted.headline} | "
            f"Skills reordered by: {priority} | "
            f"Experience reordered by relevance to {archetype} | "
            f"Detected gaps: {gaps} → suggest in interview as 'in training/interested'"
        )

    priority = ", ".join(config["skill_priority"])
    gaps = ", ".join(missing_keywords[:5])
    return (
        f"[ARQUETIPO: {archetype.upper()}] "
        f"Headline adaptado a: {adapted.headline} | "
        f"Skills reordenados por: {priority} | "
        f"Experiencia reordenada por relevancia a {archetype} | "
        f"Gaps detectados: {gaps} → sugerir en entrevista como 'en formación/interés'"
    )


def infer_archetype(generated: GeneratedProfile) -> str:
    """Infer archetype from stored profile, falling back to fullstack."""
    arch = getattr(generated, "archetype", "") or ""
    if arch in ARCHETYPES:
        return arch
    notes = getattr(generated, "adaptation_notes", "") or ""
    for key in ARCHETYPES:
        if f"[ARQUETIPO: {key.upper()}]" in notes or f"[ARCHETYPE: {key.upper()}]" in notes:
            return key
    return "fullstack"


def localize_generated_profile(generated: GeneratedProfile, lang: str) -> GeneratedProfile:
    """Return a copy of generated rendered for `lang`.

    Localizes labels-facing content (headline, summary, adaptation notes, lang
    metadata). User-authored content (experience descriptions, achievements,
    project descriptions) is preserved as-is to avoid invention/translation errors.
    """
    lang = "en" if lang == "en" else "es"
    current = getattr(generated, "lang", "es") or "es"
    if current == lang and getattr(generated.profile_data, "lang", "es") == lang:
        return generated

    archetype = infer_archetype(generated)
    config = ARCHETYPES.get(archetype, ARCHETYPES["fullstack"])
    profile_data = generated.profile_data.model_copy(deep=True)
    profile_data.lang = lang
    profile_data.headline = adapt_headline(profile_data, archetype, None, lang)
    profile_data.summary = adapt_summary(profile_data, archetype, None, lang)

    localized = generated.model_copy(deep=True)
    localized.lang = lang
    localized.archetype = archetype
    localized.profile_data = profile_data
    localized.adaptation_notes = _build_notes(archetype, config, profile_data, localized.missing_keywords, lang)
    return localized


# Need hashlib for the function above
import hashlib