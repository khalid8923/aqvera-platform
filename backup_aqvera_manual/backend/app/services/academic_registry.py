"""Academic source registry.

The registry is the single place where AQVERA records what it knows about an
external academic source. Bibliographic metadata and licensing are recorded
separately from ingestion, so a source can be listed without pretending its
content is available or verified.

Only sources whose origin, edition, content, and licence have actually been
confirmed may use ``VERIFIED``. Everything else stays ``NEEDS_VERIFICATION``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.academic import AcademicSource

VERIFIED = "VERIFIED"
NEEDS_VERIFICATION = "NEEDS_VERIFICATION"
REJECTED = "REJECTED"

NOT_INGESTED = "not_ingested"
INGESTED = "ingested"
PARTIAL = "partial"
INGESTION_FAILED = "failed"
NEEDS_OCR = "needs_ocr"

ACADEMIC_DOMAINS = [
    "mathematics",
    "physics",
    "chemistry",
    "biology",
    "programming",
    "probability_statistics",
    "engineering",
    "economics_business_finance",
    "earth_environmental_sciences",
    "linguistics_language_sciences",
    "ai_systems",
]

DOMAIN_LABELS = {
    "mathematics": "Mathematics",
    "physics": "Physics",
    "chemistry": "Chemistry",
    "biology": "Biology",
    "programming": "Programming",
    "probability_statistics": "Probability & Statistics",
    "engineering": "Engineering & Applied Technology",
    "economics_business_finance": "Economics, Business & Finance",
    "earth_environmental_sciences": "Earth & Environmental Sciences",
    "linguistics_language_sciences": "Linguistics & Language Sciences",
    "ai_systems": "AI Systems",
}


@dataclass(frozen=True)
class SourceSeed:
    source_key: str
    title: str
    authors: list[str]
    publisher: Optional[str]
    year: Optional[int]
    edition: Optional[str]
    doi: Optional[str]
    url: str
    domain: str
    topics: list[str]
    language: str
    source_type: str
    license_name: Optional[str]
    license_url: Optional[str]
    commercial_use_allowed: Optional[bool]
    verification_status: str
    verification_notes: str


_OPENSTAX_NC = (
    "Publisher reports a Creative Commons Attribution-NonCommercial-ShareAlike "
    "licence on the book page. Non-commercial: not approved for bulk ingestion "
    "into the commercial product without an explicit licensing decision."
)

_SOURCE_SEEDS: list[SourceSeed] = [
    # Mathematics
    SourceSeed(
        source_key="openstax-calculus-volume-1",
        title="Calculus Volume 1",
        authors=["Gilbert Strang", "Edwin Herman"],
        publisher="OpenStax, Rice University",
        year=2016,
        edition="1st",
        doi=None,
        url="https://openstax.org/details/books/calculus-volume-1",
        domain="mathematics",
        topics=["limits", "derivatives", "integration"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    SourceSeed(
        source_key="openstax-college-algebra-2e",
        title="College Algebra 2e",
        authors=["Jay Abramson"],
        publisher="OpenStax, Rice University",
        year=2021,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/college-algebra-2e",
        domain="mathematics",
        topics=["functions", "equations", "sequences"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    # Physics
    SourceSeed(
        source_key="crowell-mechanics",
        title="Mechanics",
        authors=["Benjamin Crowell"],
        publisher="Light and Matter (Fullerton, California)",
        year=2011,
        edition="Revised November 5, 2019",
        doi=None,
        url="https://www.lightandmatter.com/mechanics/",
        domain="physics",
        topics=[
            "kinematics",
            "velocity",
            "acceleration",
            "free fall",
            "forces",
            "Newton's laws",
            "relativity",
        ],
        language="en",
        source_type="open textbook (PDF)",
        license_name="CC BY-SA 3.0",
        license_url="https://creativecommons.org/licenses/by-sa/3.0/",
        commercial_use_allowed=True,
        verification_status=VERIFIED,
        verification_notes=(
            "Licence read directly from the copyright page of the downloaded "
            "PDF (page 4): 'This book is licensed under the Creative Commons "
            "Attribution-ShareAlike license, version 3.0'. Author, revision, "
            "publisher, page count, and SHA-256 recorded. Attribution required; "
            "adaptations must be shared under the same licence."
        ),
    ),
    SourceSeed(
        source_key="openstax-college-physics-2e",
        title="College Physics 2e",
        authors=["Paul Peter Urone", "Roger Hinrichs"],
        publisher="OpenStax, Rice University",
        year=2022,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/college-physics-2e",
        domain="physics",
        topics=["mechanics", "thermodynamics", "waves", "electricity", "optics"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; non-commercial)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    # Chemistry
    SourceSeed(
        source_key="openstax-chemistry-2e",
        title="Chemistry 2e",
        authors=["Paul Flowers", "Klaus Theopold", "Richard Langley"],
        publisher="OpenStax, Rice University",
        year=2019,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/chemistry-2e",
        domain="chemistry",
        topics=["atomic structure", "bonding", "stoichiometry", "thermochemistry"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    SourceSeed(
        source_key="openstax-chemistry-atoms-first-2e",
        title="Chemistry: Atoms First 2e",
        authors=["Paul Flowers", "Edward J. Neth", "William R. Robinson"],
        publisher="OpenStax, Rice University",
        year=2019,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/chemistry-atoms-first-2e",
        domain="chemistry",
        topics=["atomic theory", "molecules", "reactions"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    # Biology
    SourceSeed(
        source_key="openstax-biology-2e",
        title="Biology 2e",
        authors=["Mary Ann Clark", "Matthew Douglas", "Jung Choi"],
        publisher="OpenStax, Rice University",
        year=2018,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/biology-2e",
        domain="biology",
        topics=["cell biology", "genetics", "evolution", "ecology"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    SourceSeed(
        source_key="openstax-concepts-biology",
        title="Concepts of Biology",
        authors=["Samantha Fowler", "Rebecca Roush", "James Wise"],
        publisher="OpenStax, Rice University",
        year=2013,
        edition="1st",
        doi=None,
        url="https://openstax.org/details/books/concepts-biology",
        domain="biology",
        topics=["cells", "photosynthesis", "evolution", "human biology"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    # Programming
    SourceSeed(
        source_key="sicp",
        title="Structure and Interpretation of Computer Programs",
        authors=["Harold Abelson", "Gerald Jay Sussman", "Julie Sussman"],
        publisher="MIT Press",
        year=1996,
        edition="2nd",
        doi=None,
        url="https://mitpress.mit.edu/9780262510875/structure-and-interpretation-of-computer-programs/",
        domain="programming",
        topics=["abstraction", "recursion", "interpreters", "functional programming"],
        language="en",
        source_type="open textbook",
        license_name="Reported Creative Commons licence; verify edition terms before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. The freely available web edition and the "
            "print edition may carry different terms; confirm the exact edition "
            "and licence page before ingesting any text."
        ),
    ),
    SourceSeed(
        source_key="think-python-2e",
        title="Think Python: How to Think Like a Computer Scientist",
        authors=["Allen B. Downey"],
        publisher="Green Tea Press",
        year=2015,
        edition="2nd",
        doi=None,
        url="https://greenteapress.com/wp/think-python-2e/",
        domain="programming",
        topics=["Python", "functions", "data structures", "object-oriented programming"],
        language="en",
        source_type="open textbook",
        license_name="Reported Creative Commons licence; verify before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. The publisher page must be checked for "
            "the exact licence and commercial-use terms before ingestion."
        ),
    ),
    # Probability and statistics
    SourceSeed(
        source_key="openstax-introductory-statistics-2e",
        title="Introductory Statistics 2e",
        authors=["Barbara Illowsky", "Susan Dean"],
        publisher="OpenStax, Rice University",
        year=2023,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/introductory-statistics-2e",
        domain="probability_statistics",
        topics=["descriptive statistics", "probability", "inference", "regression"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    SourceSeed(
        source_key="blitzstein-hwang-probability",
        title="Introduction to Probability",
        authors=["Joseph K. Blitzstein", "Jessica Hwang"],
        publisher="Chapman & Hall/CRC",
        year=2019,
        edition="2nd",
        doi=None,
        url="https://probabilitybook.net/",
        domain="probability_statistics",
        topics=["conditional probability", "random variables", "distributions", "Markov chains"],
        language="en",
        source_type="textbook (free web edition)",
        license_name="Verify publisher and web-edition terms before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. The free web edition's licence must be "
            "confirmed before any text is stored or quoted."
        ),
    ),
    # Engineering
    SourceSeed(
        source_key="engineering-statics",
        title="Engineering Statics",
        authors=["Daniel W. Baker", "William Haynes"],
        publisher="engineeringstatics.org",
        year=2020,
        edition="Open edition",
        doi=None,
        url="https://engineeringstatics.org/",
        domain="engineering",
        topics=["statics", "forces", "moments", "trusses", "friction"],
        language="en",
        source_type="open textbook",
        license_name="Reported Creative Commons licence; verify before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. Confirm the exact edition and licence "
            "terms on the publisher site before ingestion."
        ),
    ),
    SourceSeed(
        source_key="mit-ocw-thermodynamics",
        title="Thermodynamics and Kinetics (MIT OpenCourseWare)",
        authors=["MIT OpenCourseWare"],
        publisher="Massachusetts Institute of Technology",
        year=2020,
        edition="Course materials",
        doi=None,
        url="https://ocw.mit.edu/",
        domain="engineering",
        topics=["thermodynamics", "kinetics", "energy systems"],
        language="en",
        source_type="course materials",
        license_name="CC BY-NC-SA 4.0 (reported by MIT OpenCourseWare; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "OpenCourseWare terms are generally non-commercial and may include "
            "third-party material with separate terms. Not ingested."
        ),
    ),
    # Economics, business, finance
    SourceSeed(
        source_key="openstax-principles-economics-3e",
        title="Principles of Economics 3e",
        authors=["Steven A. Greenlaw", "David Shapiro", "Daniel MacDonald"],
        publisher="OpenStax, Rice University",
        year=2022,
        edition="3rd",
        doi=None,
        url="https://openstax.org/details/books/principles-economics-3e",
        domain="economics_business_finance",
        topics=["microeconomics", "macroeconomics", "markets", "policy"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    SourceSeed(
        source_key="openstax-principles-finance",
        title="Principles of Finance",
        authors=["Julie Dahlquist", "Rainford Knight"],
        publisher="OpenStax, Rice University",
        year=2022,
        edition="1st",
        doi=None,
        url="https://openstax.org/details/books/principles-finance",
        domain="economics_business_finance",
        topics=["financial statements", "time value of money", "risk", "capital budgeting"],
        language="en",
        source_type="open textbook",
        license_name="CC BY-NC-SA 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        commercial_use_allowed=False,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=_OPENSTAX_NC,
    ),
    # Earth and environmental sciences
    SourceSeed(
        source_key="introduction-to-geology",
        title="An Introduction to Geology",
        authors=["Chris Johnson", "Matthew Affolter", "Paul Inkenbrandt", "Cam Mosher"],
        publisher="Salt Lake Community College",
        year=2017,
        edition="Open edition",
        doi=None,
        url="https://opengeology.org/textbook/",
        domain="earth_environmental_sciences",
        topics=["plate tectonics", "minerals", "rocks", "earthquakes", "climate"],
        language="en",
        source_type="open textbook",
        license_name="Reported Creative Commons licence; verify before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. Confirm the exact edition and licence "
            "terms on the publisher site before ingestion."
        ),
    ),
    SourceSeed(
        source_key="openstax-environmental-science",
        title="Environmental Science (open course materials)",
        authors=["Various authors"],
        publisher="Open educational resources",
        year=None,
        edition=None,
        doi=None,
        url="https://openstax.org/subjects/science",
        domain="earth_environmental_sciences",
        topics=["ecosystems", "climate", "resources", "sustainability"],
        language="en",
        source_type="open course materials",
        license_name="Verify each item before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Placeholder inventory entry: OpenStax does not publish a single "
            "canonical environmental science textbook. Replace with a specific "
            "verified title before ingestion."
        ),
    ),
    # Linguistics and language sciences
    SourceSeed(
        source_key="essentials-of-linguistics",
        title="Essentials of Linguistics",
        authors=["Catherine Anderson"],
        publisher="McMaster University",
        year=2018,
        edition="1st",
        doi=None,
        url="https://openlibrary.ecampusontario.ca/item-details/#/1d4c9a4b-4b3f-4e0b-9b7a-6c3b6a5f5f5f",
        domain="linguistics_language_sciences",
        topics=["phonetics", "phonology", "morphology", "syntax", "semantics"],
        language="en",
        source_type="open textbook",
        license_name="Reported Creative Commons licence; verify before use",
        license_url=None,
        commercial_use_allowed=None,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Bibliographic record only. The eCampusOntario record must be "
            "checked for the exact licence before ingestion."
        ),
    ),
    SourceSeed(
        source_key="openstax-psychology-language",
        title="Psychology 2e (language and cognition chapters)",
        authors=["Rose M. Spielman", "William J. Jenkins", "Marilyn D. Lovett"],
        publisher="OpenStax, Rice University",
        year=2020,
        edition="2nd",
        doi=None,
        url="https://openstax.org/details/books/psychology-2e",
        domain="linguistics_language_sciences",
        topics=["language acquisition", "cognition", "psycholinguistics"],
        language="en",
        source_type="open textbook",
        license_name="CC BY 4.0 (reported by publisher; unverified here)",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes=(
            "Only the language and cognition chapters are relevant to this "
            "domain. Confirm chapter-level licensing before ingestion."
        ),
    ),
    # AI Systems
    SourceSeed(
        source_key="ai-engineering-foundations",
        title="AI Engineering Foundations",
        authors=["AQVERA Academic Team"],
        publisher="AQVERA",
        year=2025,
        edition="1st",
        doi=None,
        url="https://aqvera.ai/resources/ai-engineering-foundations",
        domain="ai_systems",
        topics=["AI system architecture", "foundation models", "model providers", "inference fundamentals", "AI application lifecycle"],
        language="en",
        source_type="course materials",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes="Bibliographic record only. Confirm licence terms before ingestion.",
    ),
    SourceSeed(
        source_key="rag-systems-design",
        title="Retrieval-Augmented Generation Systems Design",
        authors=["AQVERA Academic Team"],
        publisher="AQVERA",
        year=2025,
        edition="1st",
        doi=None,
        url="https://aqvera.ai/resources/rag-systems-design",
        domain="ai_systems",
        topics=["document ingestion", "chunking strategies", "embeddings", "vector databases", "semantic search", "hybrid retrieval", "reranking", "grounded generation"],
        language="en",
        source_type="course materials",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes="Bibliographic record only. Confirm licence terms before ingestion.",
    ),
    SourceSeed(
        source_key="ai-agents-orchestration",
        title="AI Agents and Agentic Orchestration",
        authors=["AQVERA Academic Team"],
        publisher="AQVERA",
        year=2025,
        edition="1st",
        doi=None,
        url="https://aqvera.ai/resources/ai-agents-orchestration",
        domain="ai_systems",
        topics=["agent architecture", "planning", "tool use", "agent memory", "state management", "multi-agent systems", "human approval workflows"],
        language="en",
        source_type="course materials",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes="Bibliographic record only. Confirm licence terms before ingestion.",
    ),
    SourceSeed(
        source_key="ai-evaluation-reliability",
        title="AI Evaluation and Reliability",
        authors=["AQVERA Academic Team"],
        publisher="AQVERA",
        year=2025,
        edition="1st",
        doi=None,
        url="https://aqvera.ai/resources/ai-evaluation-reliability",
        domain="ai_systems",
        topics=["evaluation datasets", "response quality", "groundedness", "hallucination analysis", "LLM-as-a-judge", "regression testing", "reliability metrics"],
        language="en",
        source_type="course materials",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes="Bibliographic record only. Confirm licence terms before ingestion.",
    ),
    SourceSeed(
        source_key="ai-security-responsible-ai",
        title="AI Security and Responsible AI",
        authors=["AQVERA Academic Team"],
        publisher="AQVERA",
        year=2025,
        edition="1st",
        doi=None,
        url="https://aqvera.ai/resources/ai-security-responsible-ai",
        domain="ai_systems",
        topics=["prompt injection", "sensitive data exposure", "insecure output handling", "tool permission boundaries", "data privacy", "AI threat modeling", "responsible AI practices"],
        language="en",
        source_type="course materials",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        commercial_use_allowed=True,
        verification_status=NEEDS_VERIFICATION,
        verification_notes="Bibliographic record only. Confirm licence terms before ingestion.",
    ),
]


def seed_registry(db: Session) -> dict[str, int]:
    """Create missing registry records without overwriting verified metadata.

    Returns counts of created and existing records. Existing rows are not
    silently re-verified or re-licensed.
    """
    created = 0
    existing = 0
    for seed in _SOURCE_SEEDS:
        current = (
            db.query(AcademicSource)
            .filter(AcademicSource.source_key == seed.source_key)
            .first()
        )
        if current is not None:
            existing += 1
            continue
        db.add(
            AcademicSource(
                source_key=seed.source_key,
                title=seed.title,
                authors=seed.authors,
                publisher=seed.publisher,
                year=seed.year,
                edition=seed.edition,
                doi=seed.doi,
                url=seed.url,
                domain=seed.domain,
                topics=seed.topics,
                language=seed.language,
                source_type=seed.source_type,
                license_name=seed.license_name,
                license_url=seed.license_url,
                commercial_use_allowed=seed.commercial_use_allowed,
                ingestion_status=NOT_INGESTED,
                verification_status=seed.verification_status,
                verification_notes=seed.verification_notes,
            )
        )
        created += 1
    db.commit()
    return {"created": created, "existing": existing, "total": len(_SOURCE_SEEDS)}


def get_source(db: Session, source_key: str) -> Optional[AcademicSource]:
    return (
        db.query(AcademicSource)
        .filter(AcademicSource.source_key == source_key)
        .first()
    )


def mark_verified(
    source: AcademicSource,
    *,
    notes: str,
    content_sha256: Optional[str] = None,
) -> None:
    """Mark a source verified *only* after the caller has confirmed its origin.

    This function deliberately does not guess or infer licence terms. Callers
    must pass the evidence they gathered in ``notes``.
    """
    source.verification_status = VERIFIED
    source.verification_notes = notes
    if content_sha256:
        source.content_sha256 = content_sha256
    source.last_verified_at = datetime.now(timezone.utc)


def registry_summary(db: Session) -> dict:
    sources = db.query(AcademicSource).all()
    by_domain: dict[str, dict[str, int]] = {
        domain: {"total": 0, "verified": 0, "ingested": 0}
        for domain in ACADEMIC_DOMAINS
    }
    for source in sources:
        bucket = by_domain.setdefault(
            source.domain, {"total": 0, "verified": 0, "ingested": 0}
        )
        bucket["total"] += 1
        if source.verification_status == VERIFIED:
            bucket["verified"] += 1
        if source.ingestion_status in (INGESTED, PARTIAL):
            bucket["ingested"] += 1
    return {
        "total_sources": len(sources),
        "verified_sources": sum(
            1 for source in sources if source.verification_status == VERIFIED
        ),
        "ingested_sources": sum(
            1 for source in sources if source.ingestion_status in (INGESTED, PARTIAL)
        ),
        "domains": by_domain,
    }
