from datetime import date
from enum import Enum
from typing import Annotated, Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict


class SeniorityLevel(str, Enum):
    JUNIOR = "Junior"
    SEMI_SENIOR = "Semi-Senior"
    SENIOR = "Senior"
    LEAD = "Lead"
    PRINCIPAL = "Principal"


class EmploymentType(str, Enum):
    FULL_TIME = "Tiempo completo"
    PART_TIME = "Medio tiempo"
    CONTRACT = "Contrato"
    FREELANCE = "Freelance"
    INTERNSHIP = "Prácticas"


class WorkModality(str, Enum):
    ONSITE = "Presencial"
    HYBRID = "Híbrido"
    REMOTE = "Remoto"


class SkillCategory(str, Enum):
    LANGUAGE = "Lenguajes"
    FRAMEWORK = "Frameworks"
    DATABASE = "Bases de datos"
    CLOUD = "Cloud & DevOps"
    TOOL = "Herramientas"
    METHODOLOGY = "Metodologías"
    SOFT = "Habilidades blandas"
    OTHER = "Otros"


class ContactInfo(BaseModel):
    email: Annotated[str, Field(pattern=r"^[^@]+@[^@]+\.[^@]+$")]
    phone: Annotated[str, Field(min_length=8, max_length=20)] = ""
    linkedin: Annotated[str, Field(pattern=r"^https?://(www\.)?linkedin\.com/in/.+$")] = ""
    github: Annotated[str, Field(pattern=r"^https?://(www\.)?github\.com/.+$")] = ""
    portfolio: Annotated[str, Field(pattern=r"^https?://.+$")] = ""
    location: Annotated[str, Field(max_length=100)] = ""


class Skill(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=50)]
    category: SkillCategory
    level: Annotated[int, Field(ge=1, le=5, description="1=Básico, 5=Experto")]
    years_experience: Annotated[float, Field(ge=0, le=30)] = 0
    certified: bool = False


class Experience(BaseModel):
    company: Annotated[str, Field(min_length=1, max_length=100)]
    role: Annotated[str, Field(min_length=1, max_length=100)]
    start_date: date
    end_date: date | None = None
    current: bool = False
    description: Annotated[str, Field(max_length=2000)]
    achievements: Annotated[list[str], Field(min_length=0, max_length=6)] = []
    technologies: Annotated[list[str], Field(min_length=0, max_length=20)] = []
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    modality: WorkModality = WorkModality.ONSITE
    location: Annotated[str, Field(max_length=100)] = ""

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v, info):
        if v and info.data.get("start_date") and v < info.data["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v


class Education(BaseModel):
    institution: Annotated[str, Field(min_length=1, max_length=150)]
    degree: Annotated[str, Field(min_length=1, max_length=150)]
    field_of_study: Annotated[str, Field(max_length=100)] = ""
    start_date: date
    end_date: date | None = None
    current: bool = False
    description: Annotated[str, Field(max_length=500)] = ""
    gpa: Annotated[float, Field(ge=0, le=4.0)] | None = None
    honors: Annotated[list[str], Field(max_length=5)] = []


class Certification(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=150)]
    issuer: Annotated[str, Field(min_length=1, max_length=100)]
    issue_date: date
    expiry_date: date | None = None
    credential_id: Annotated[str, Field(max_length=100)] = ""
    credential_url: Annotated[str, Field(max_length=500)] = ""

    @field_validator("credential_url", mode="after")
    @classmethod
    def validate_credential_url(cls, v):
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class Project(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=100)]
    description: Annotated[str, Field(max_length=1000)]
    technologies: Annotated[list[str], Field(max_length=15)] = []
    url: Annotated[str, Field(max_length=500)] = ""
    github: Annotated[str, Field(max_length=500)] = ""
    start_date: date | None = None
    end_date: date | None = None
    highlights: Annotated[list[str], Field(max_length=5)] = []

    @field_validator("url", "github", mode="after")
    @classmethod
    def validate_url(cls, v):
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class Language(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=50)]
    level: Annotated[Literal["A1", "A2", "B1", "B2", "C1", "C2", "Nativo"], Field(default="B2")]
    certified: bool = False


class MasterProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")] = "1.0.0"
    updated_at: date = Field(default_factory=date.today)
    lang: Literal["es", "en"] = "es"

    full_name: Annotated[str, Field(min_length=2, max_length=100)]
    headline: Annotated[str, Field(min_length=10, max_length=200)]
    summary: Annotated[str, Field(min_length=50, max_length=1500)]
    contact: ContactInfo
    photo_path: Annotated[str, Field(max_length=200)] = ""

    skills: Annotated[list[Skill], Field(min_length=5, max_length=50)] = []
    experience: Annotated[list[Experience], Field(min_length=1, max_length=15)] = []
    education: Annotated[list[Education], Field(max_length=10)] = []
    certifications: Annotated[list[Certification], Field(max_length=20)] = []
    projects: Annotated[list[Project], Field(max_length=15)] = []
    languages: Annotated[list[Language], Field(max_length=10)] = []

    target_roles: Annotated[list[str], Field(max_length=10)] = []
    target_seniority: SeniorityLevel = SeniorityLevel.SENIOR
    preferred_modality: WorkModality = WorkModality.HYBRID
    salary_expectation: Annotated[str, Field(max_length=100)] = ""
    availability: Annotated[str, Field(max_length=200)] = ""
    willing_to_relocate: bool = False

    @field_validator("skills")
    @classmethod
    def validate_unique_skills(cls, v):
        names = [s.name.lower() for s in v]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate skill names found")
        return v

    @field_validator("experience")
    @classmethod
    def validate_experience_order(cls, v):
        if len(v) > 1:
            sorted_exp = sorted(v, key=lambda x: x.start_date, reverse=True)
            if v != sorted_exp:
                raise ValueError("Experience must be ordered by start_date descending (most recent first)")
        return v


class JobOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, Field(min_length=3, max_length=150)]
    company: Annotated[str, Field(min_length=1, max_length=100)]
    description: Annotated[str, Field(min_length=100, max_length=10000)]
    requirements: Annotated[str, Field(max_length=5000)] = ""
    responsibilities: Annotated[str, Field(max_length=5000)] = ""
    location: Annotated[str, Field(max_length=100)] = ""
    modality: WorkModality = WorkModality.HYBRID
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    seniority: SeniorityLevel | None = None
    salary_range: Annotated[str, Field(max_length=100)] = ""
    technologies: Annotated[list[str], Field(max_length=30)] = []
    nice_to_have: Annotated[list[str], Field(max_length=15)] = []
    source_url: Annotated[str, Field(pattern=r"^https?://.+$")] = ""
    source_platform: Annotated[str, Field(max_length=50)] = ""
    posted_date: date | None = None
    scraped_at: date = Field(default_factory=date.today)


class GeneratedProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, Field(min_length=1, max_length=64)]
    master_profile_version: str
    job_offer_hash: Annotated[str, Field(min_length=32, max_length=64)]
    similarity_score: Annotated[float, Field(ge=0.0, le=1.0)]
    created_at: date = Field(default_factory=date.today)
    lang: Literal["es", "en"] = "es"
    archetype: str = ""
    profile_data: MasterProfile
    matched_keywords: Annotated[list[str], Field(max_length=30)] = []
    missing_keywords: Annotated[list[str], Field(max_length=20)] = []
    adaptation_notes: Annotated[str, Field(max_length=2000)] = ""
    photo_enabled: bool = True


class ProfileIndexEntry(BaseModel):
    id: str
    job_title: str
    company: str
    similarity_score: float
    created_at: date
    profile_path: str
    keywords_hash: str
    master_version: str


class ProfileIndex(BaseModel):
    entries: Annotated[list[ProfileIndexEntry], Field(default_factory=list)]

    def add_entry(self, entry: ProfileIndexEntry) -> None:
        self.entries.append(entry)
        self.entries.sort(key=lambda e: e.created_at, reverse=True)

    def find_similar(self, keywords_hash: str, threshold: float = 0.85) -> list[ProfileIndexEntry]:
        return [e for e in self.entries if e.keywords_hash == keywords_hash and e.similarity_score >= threshold]