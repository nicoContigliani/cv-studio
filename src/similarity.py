import hashlib
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Annotated

import numpy as np
from pydantic import Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .schema import JobOffer, MasterProfile, ProfileIndex, ProfileIndexEntry, GeneratedProfile


STOPWORDS_ES = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "y", "o", "u", "e", "ni",
    "que", "de", "del", "en", "a", "por", "para", "con", "sin", "sobre", "bajo",
    "entre", "hacia", "desde", "hasta", "se", "su", "sus", "mi", "mis", "tu", "tus",
    "nuestro", "nuestra", "vuestro", "vuestra", "este", "esta", "estos", "estas",
    "ese", "esa", "esos", "esas", "aquel", "aquella", "aquellos", "aquellas",
    "como", "más", "menos", "muy", "mucho", "mucha", "muchos", "muchas", "poco",
    "poca", "pocos", "pocas", "todo", "toda", "todos", "todas", "algun", "alguna",
    "algunos", "algunas", "ningún", "ninguna", "ningunos", "ningunas", "cual",
    "cuales", "cuando", "donde", "quien", "quienes", "cuyo", "cuya", "cuyos",
    "cuyas", "ser", "estar", "tener", "hacer", "ir", "ver", "dar", "saber", "querer",
    "llegar", "pasar", "deber", "poner", "parecer", "quedar", "creer", "hablar",
    "llevar", "dejar", "seguir", "encontrar", "llamar", "venir", "pensar", "salir",
    "volver", "tomar", "conocer", "vivir", "sentir", "tratar", "mirar", "contar",
    "buscar", "existir", "entrar", "trabajar", "escribir", "producir", "ocurrir",
    "entender", "pedir", "recibir", "recordar", "terminar", "permitir", "aparecer",
    "ayudar", "comenzar", "servir", "sacar", "necesitar", "mantener", "resultar",
    "leer", "cambiar", "ganar", "entender", "morir", "presentar", "lograr", "usar",
    "suceder", "ofrecer", "aprender", "crear", "formar", "considerar", "producir",
    "realizar", "proveer", "establecer", "continuar", "convertir", "responder",
    "desarrollar", "mostrar", "incluir", "implementar", "diseñar", "gestionar",
    "optimizar", "mejorar", "reducir", "aumentar", "crear", "construir", "liderar",
    "colaborar", "comunicar", "analizar", "resolver", "automatizar", "integrar"
}

TECH_KEYWORDS = {
    "python", "javascript", "typescript", "java", "c#", "c++", "go", "rust", "php",
    "ruby", "swift", "kotlin", "scala", "r", "matlab", "sql", "nosql", "mongodb",
    "postgresql", "mysql", "redis", "elasticsearch", "docker", "kubernetes", "aws",
    "azure", "gcp", "terraform", "ansible", "jenkins", "gitlab", "github", "ci/cd",
    "react", "vue", "angular", "svelte", "nextjs", "nuxt", "django", "flask", "fastapi",
    "spring", "nodejs", "express", "nestjs", "graphql", "rest", "grpc", "microservices",
    "machine learning", "deep learning", "nlp", "computer vision", "data science",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "kafka", "rabbitmq",
    "agile", "scrum", "kanban", "jira", "confluence", "testing", "tdd", "bdd", "jest",
    "pytest", "cypress", "playwright", "linux", "bash", "git", "vim", "vscode"
}


def extract_keywords(text: str, max_keywords: int = 50) -> list[str]:
    text_lower = text.lower()
    words = re.findall(r"[a-záéíóúñ0-9+#.]+", text_lower)
    filtered = [w for w in words if w not in STOPWORDS_ES and len(w) > 2]
    tech_found = [w for w in filtered if w in TECH_KEYWORDS]
    other = [w for w in filtered if w not in TECH_KEYWORDS]
    combined = tech_found + other
    freq = Counter(combined)
    return [kw for kw, _ in freq.most_common(max_keywords)]


def compute_keywords_hash(keywords: list[str]) -> str:
    sorted_kw = sorted(kw.lower() for kw in keywords)
    return hashlib.sha256("|".join(sorted_kw).encode()).hexdigest()[:16]


def jaccard_similarity(set1: set[str], set2: set[str]) -> float:
    if not set1 and not set2:
        return 1.0
    if not set1 or not set2:
        return 0.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union


def sequence_similarity(text1: str, text2: str) -> float:
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()


class SimilarityEngine:
    def __init__(
        self,
        tfidf_weight: float = 0.5,
        jaccard_weight: float = 0.3,
        sequence_weight: float = 0.2,
        threshold: float = 0.75
    ):
        self.tfidf_weight = tfidf_weight
        self.jaccard_weight = jaccard_weight
        self.sequence_weight = sequence_weight
        self.threshold = threshold
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words=list(STOPWORDS_ES),
            ngram_range=(1, 2),
            max_features=5000,
            min_df=1,
            max_df=1.0
        )
        self._fitted = False
        self._master_vector = None

    def fit_master_profile(self, profile: MasterProfile) -> None:
        master_text = self._profile_to_text(profile)
        self.vectorizer.fit([master_text])
        self._master_vector = self.vectorizer.transform([master_text])
        self._fitted = True

    def _profile_to_text(self, profile: MasterProfile) -> str:
        parts = [
            profile.headline,
            profile.summary,
            " ".join(s.name for s in profile.skills),
            " ".join(e.description for e in profile.experience),
            " ".join(e.role for e in profile.experience),
            " ".join(a for e in profile.experience for a in e.achievements),
            " ".join(t for e in profile.experience for t in e.technologies),
            " ".join(p.description for p in profile.projects),
            " ".join(t for p in profile.projects for t in p.technologies),
        ]
        return " ".join(filter(None, parts))

    def _offer_to_text(self, offer: JobOffer) -> str:
        parts = [
            offer.title,
            offer.description,
            offer.requirements,
            offer.responsibilities,
            " ".join(offer.technologies),
            " ".join(offer.nice_to_have),
        ]
        return " ".join(filter(None, parts))

    def compute_similarity(self, profile: MasterProfile, offer: JobOffer) -> float:
        if not self._fitted:
            self.fit_master_profile(profile)

        offer_text = self._offer_to_text(offer)
        offer_vector = self.vectorizer.transform([offer_text])

        tfidf_sim = float(cosine_similarity(self._master_vector, offer_vector)[0][0])

        master_keywords = set(extract_keywords(self._profile_to_text(profile)))
        offer_keywords = set(extract_keywords(offer_text))
        jaccard_sim = jaccard_similarity(master_keywords, offer_keywords)

        master_text = self._profile_to_text(profile)
        sequence_sim = sequence_similarity(master_text, offer_text)

        combined = (
            self.tfidf_weight * tfidf_sim +
            self.jaccard_weight * jaccard_sim +
            self.sequence_weight * sequence_sim
        )
        return min(1.0, max(0.0, combined))

    def get_matched_keywords(self, profile: MasterProfile, offer: JobOffer) -> tuple[list[str], list[str]]:
        master_keywords = set(extract_keywords(self._profile_to_text(profile)))
        offer_keywords = set(extract_keywords(self._offer_to_text(offer)))
        matched = sorted(master_keywords & offer_keywords)
        missing = sorted(offer_keywords - master_keywords)
        return matched, missing

    def is_similar_cached(self, index: ProfileIndex, offer: JobOffer, profile: MasterProfile) -> GeneratedProfile | None:
        offer_keywords = extract_keywords(self._offer_to_text(offer))
        keywords_hash = compute_keywords_hash(offer_keywords)

        for entry in index.entries:
            if entry.keywords_hash == keywords_hash:
                similarity = self.compute_similarity(profile, offer)
                if similarity >= self.threshold:
                    profile_path = Path(entry.profile_path)
                    if profile_path.exists():
                        with open(profile_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        return GeneratedProfile(**data)
        return None

    def compute_keywords_hash_for_offer(self, offer: JobOffer) -> str:
        offer_keywords = extract_keywords(self._offer_to_text(offer))
        return compute_keywords_hash(offer_keywords)


def create_generated_profile(
    profile: MasterProfile,
    offer: JobOffer,
    similarity_score: float,
    matched_keywords: list[str],
    missing_keywords: list[str],
    adaptation_notes: str,
    photo_enabled: bool = True,
    lang: str = "es"
) -> GeneratedProfile:
    offer_text = f"{offer.title} {offer.description} {offer.requirements}"
    offer_hash = hashlib.sha256(offer_text.encode()).hexdigest()[:32]

    from datetime import date
    company_slug = offer.company.lower().replace(' ', '-')[:20]
    title_slug = offer.title.lower().replace(' ', '-')[:20]
    date_str = date.today().isoformat().replace('-', '')
    profile_id = f"{company_slug}-{title_slug}-{date_str}"[:64]

    # Do not mutate caller profile; copy lang into generated/profile_data view.
    profile_data = profile.model_copy(deep=True)
    profile_data.lang = lang

    return GeneratedProfile(
        id=profile_id,
        master_profile_version=profile.version,
        job_offer_hash=offer_hash,
        similarity_score=similarity_score,
        lang=lang,
        profile_data=profile_data,
        matched_keywords=matched_keywords[:30],
        missing_keywords=missing_keywords[:20],
        adaptation_notes=adaptation_notes,
        photo_enabled=photo_enabled
    )