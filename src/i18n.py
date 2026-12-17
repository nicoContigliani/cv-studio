"""Localization helpers for CV rendering (Spanish / English).

All user-facing labels that appear in the generated CV live here so the
template stays language-agnostic. The actual CV *content* (summary,
achievements, roles...) comes from the profile data and is produced in the
requested language by the adapter.
"""

from __future__ import annotations

SUPPORTED_LANGS = ("es", "en")
DEFAULT_LANG = "es"


def normalize_lang(lang: str | None) -> str:
    """Return a supported language code, defaulting to Spanish on bad input."""
    if isinstance(lang, str) and lang.lower() in SUPPORTED_LANGS:
        return lang.lower()
    return DEFAULT_LANG


LABELS: dict[str, dict[str, str]] = {
    "es": {
        "summary": "Resumen Profesional",
        "skills": "Competencias Técnicas",
        "experience": "Experiencia Profesional",
        "education": "Educación",
        "certifications": "Certificaciones",
        "projects": "Proyectos Destacados",
        "languages": "Idiomas",
        "current": "Actualidad",
        "present": "Presente",
        "gpa": "Promedio",
        "honors": "Menciones",
        "issued": "Emitida",
        "expires": "Expira",
        "certified": "(Certificado)",
        "demo": "Ver demo",
        "code": "Código",
        "photo_alt": "Foto de perfil",
        "footer": "Generado con CamalJobs",
    },
    "en": {
        "summary": "Professional Summary",
        "skills": "Technical Skills",
        "experience": "Professional Experience",
        "education": "Education",
        "certifications": "Certifications",
        "projects": "Featured Projects",
        "languages": "Languages",
        "current": "Present",
        "present": "Present",
        "gpa": "GPA",
        "honors": "Honors",
        "issued": "Issued",
        "expires": "Expires",
        "certified": "(Certified)",
        "demo": "View demo",
        "code": "Code",
        "photo_alt": "Profile photo",
        "footer": "Generated with CamalJobs",
    },
}

# SkillCategory enum values (Spanish) -> localized display label.
CATEGORY_LABELS: dict[str, dict[str, str]] = {
    "es": {
        "Lenguajes": "Lenguajes",
        "Frameworks": "Frameworks",
        "Bases de datos": "Bases de datos",
        "Cloud & DevOps": "Cloud & DevOps",
        "Herramientas": "Herramientas",
        "Metodologías": "Metodologías",
        "Habilidades blandas": "Habilidades blandas",
        "Otros": "Otros",
    },
    "en": {
        "Lenguajes": "Languages",
        "Frameworks": "Frameworks",
        "Bases de datos": "Databases",
        "Cloud & DevOps": "Cloud & DevOps",
        "Herramientas": "Tools",
        "Metodologías": "Methodologies",
        "Habilidades blandas": "Soft Skills",
        "Otros": "Other",
    },
}

# Language.level enum values -> localized display label.
LANG_LEVELS: dict[str, dict[str, str]] = {
    "es": {"Nativo": "Nativo"},
    "en": {"Nativo": "Native"},
}


def get_labels(lang: str | None) -> dict[str, str]:
    return LABELS.get(normalize_lang(lang), LABELS[DEFAULT_LANG])


def get_category_labels(lang: str | None) -> dict[str, str]:
    return CATEGORY_LABELS.get(normalize_lang(lang), CATEGORY_LABELS[DEFAULT_LANG])


def get_lang_levels(lang: str | None) -> dict[str, str]:
    return LANG_LEVELS.get(normalize_lang(lang), LANG_LEVELS[DEFAULT_LANG])


def category_label(category_value: str, lang: str | None) -> str:
    return get_category_labels(lang).get(category_value, category_value)