"""CamalJobs - ATS-friendly CV generator for job applications."""

from .schema import (
    MasterProfile,
    JobOffer,
    GeneratedProfile,
    ProfileIndex,
    ProfileIndexEntry,
    ContactInfo,
    Skill,
    SkillCategory,
    Experience,
    EmploymentType,
    WorkModality,
    Education,
    Certification,
    Project,
    Language,
    SeniorityLevel,
)
from .similarity import SimilarityEngine, create_generated_profile
from .renderer import create_renderer, CVRenderer
from .cli import CamalJobsCLI, main

__version__ = "1.0.0"
__all__ = [
    "MasterProfile",
    "JobOffer",
    "GeneratedProfile",
    "ProfileIndex",
    "ProfileIndexEntry",
    "ContactInfo",
    "Skill",
    "SkillCategory",
    "Experience",
    "EmploymentType",
    "WorkModality",
    "Education",
    "Certification",
    "Project",
    "Language",
    "SeniorityLevel",
    "SimilarityEngine",
    "create_generated_profile",
    "create_renderer",
    "CVRenderer",
    "CamalJobsCLI",
    "main",
]