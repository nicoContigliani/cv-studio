import base64
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Annotated

from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import Field
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

from .schema import GeneratedProfile, MasterProfile, ProfileIndex, ProfileIndexEntry
from .i18n import get_labels, get_category_labels, get_lang_levels, normalize_lang
from .adapter import localize_generated_profile


class CVRenderer:
    def __init__(
        self,
        templates_dir: Path,
        output_dir: Path,
        profiles_dir: Path,
        assets_dir: Path
    ):
        self.templates_dir = templates_dir
        self.output_dir = output_dir
        self.profiles_dir = profiles_dir
        self.assets_dir = assets_dir

        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

        self.env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self.font_config = FontConfiguration()

    def _resolve_photo_path(self, profile: MasterProfile, photo_enabled: bool, for_pdf: bool = False) -> str | None:
        if not photo_enabled:
            return None
        
        # Auto-detect any image in assets/ if photo_path not set or doesn't exist
        photo_path = None
        if profile.photo_path:
            candidate = self.assets_dir / profile.photo_path
            if candidate.exists():
                photo_path = candidate
        
        # Fallback: find first image in assets/
        if photo_path is None:
            for ext in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
                matches = list(self.assets_dir.glob(f'*{ext}'))
                if matches:
                    photo_path = matches[0]
                    break
        
        if photo_path and photo_path.exists():
            if for_pdf:
                # For PDF generation, use file:// URI that WeasyPrint can resolve
                return photo_path.resolve().as_uri()
            else:
                # For HTML preview, use FastAPI static serving URL
                return f"/assets/{photo_path.name}"
        return None

    def _build_context(self, generated: GeneratedProfile, photo_enabled: bool, photo_uri: str | None) -> dict:
        lang = normalize_lang(getattr(generated, "lang", None) or getattr(generated.profile_data, "lang", None))
        return {
            "profile": generated.profile_data,
            "photo_enabled": photo_enabled and photo_uri is not None,
            "resolved_photo_path": photo_uri if photo_uri else "",
            "generated": generated,
            "lang": lang,
            "labels": get_labels(lang),
            "category_labels": get_category_labels(lang),
            "lang_levels": get_lang_levels(lang),
        }

    def _resolve_lang(self, generated: GeneratedProfile, lang: str | None) -> GeneratedProfile:
        if lang is None:
            return generated
        lang = normalize_lang(lang)
        return localize_generated_profile(generated, lang)

    def render_html(self, generated: GeneratedProfile, photo_enabled: bool = True, lang: str | None = None) -> str:
        generated = self._resolve_lang(generated, lang)
        template = self.env.get_template("cv_ats.html")
        photo_uri = self._resolve_photo_path(generated.profile_data, photo_enabled, for_pdf=False)
        return template.render(**self._build_context(generated, photo_enabled, photo_uri))

    def render_pdf_html(self, generated: GeneratedProfile, photo_enabled: bool = True, lang: str | None = None) -> str:
        """Render HTML specifically for PDF generation with file:// photo paths."""
        generated = self._resolve_lang(generated, lang)
        template = self.env.get_template("cv_ats.html")
        photo_uri = self._resolve_photo_path(generated.profile_data, photo_enabled, for_pdf=True)
        return template.render(**self._build_context(generated, photo_enabled, photo_uri))

    def render_preview(self, generated: GeneratedProfile, photo_enabled: bool = True, lang: str | None = None) -> Path:
        html_content = self.render_html(generated, photo_enabled, lang=lang)
        suffix = f"_{normalize_lang(lang)}" if lang else ""
        preview_path = self.output_dir / f"preview_{generated.id}{suffix}.html"
        preview_path.write_text(html_content, encoding="utf-8")
        return preview_path

    def render_pdf_preview(self, generated: GeneratedProfile, photo_enabled: bool = True, lang: str | None = None) -> Path:
        """Generate a real PDF preview using WeasyPrint with @page margins applied."""
        html_content = self.render_pdf_html(generated, photo_enabled, lang=lang)
        suffix = f"_{normalize_lang(lang)}" if lang else ""
        preview_path = self.output_dir / f"preview_{generated.id}{suffix}.pdf"

        html_doc = HTML(string=html_content, base_url=str(self.templates_dir))
        html_doc.write_pdf(
            str(preview_path),
            font_config=self.font_config,
            presentational_hints=True
        )

        return preview_path

    def render_pdf(self, generated: GeneratedProfile, photo_enabled: bool = True, output_name: str | None = None, lang: str | None = None) -> Path:
        generated = self._resolve_lang(generated, lang)
        html_content = self.render_pdf_html(generated, photo_enabled, lang=None)

        if output_name is None:
            lang_suffix = f"_{generated.lang}" if lang else ""
            output_name = f"CV_{generated.profile_data.full_name.replace(' ', '_')}_{generated.id}{lang_suffix}.pdf"

        pdf_path = self.output_dir / output_name

        html_doc = HTML(string=html_content, base_url=str(self.templates_dir))
        html_doc.write_pdf(
            str(pdf_path),
            font_config=self.font_config,
            presentational_hints=True
        )

        return pdf_path

    def save_profile_json(self, generated: GeneratedProfile) -> Path:
        profile_path = self.profiles_dir / f"{generated.id}.json"
        data = generated.model_dump(mode="json")
        profile_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return profile_path

    def load_profile_json(self, profile_id: str) -> GeneratedProfile | None:
        profile_path = self.profiles_dir / f"{profile_id}.json"
        if not profile_path.exists():
            return None
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        return GeneratedProfile(**data)

    def update_index(self, index: ProfileIndex, entry: ProfileIndexEntry) -> ProfileIndex:
        index.add_entry(entry)
        return index

    def save_index(self, index: ProfileIndex, index_path: Path) -> None:
        data = index.model_dump(mode="json")
        index_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def load_index(self, index_path: Path) -> ProfileIndex:
        if not index_path.exists():
            return ProfileIndex(entries=[])
        data = json.loads(index_path.read_text(encoding="utf-8"))
        return ProfileIndex(**data)


def create_renderer(base_dir: Path) -> CVRenderer:
    return CVRenderer(
        templates_dir=base_dir / "templates",
        output_dir=base_dir / "output",
        profiles_dir=base_dir / "profiles",
        assets_dir=base_dir / "assets"
    )