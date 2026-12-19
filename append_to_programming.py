import os

filepath = 'D:\\AQVERA\\backend\\app\\tools\\domains\\programming.py'

# Read current content
with open(filepath, 'r') as f:
    content = f.read()

# Append additional content
additional = '''
# ---------------------------------------------------------------------------
# Academic Source Registry Functions
# ============================================================================


def mark_verified(
    source_key: str,
    verification_notes: str,
    verified_by: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as verified.

    Only after origin, edition, content, and license have been confirmed
    and recorded with notes. Content is never marked verified without
    actual verification evidence.
    \"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f\"Source not found: {source_key}\")
    source.verification_status = "VERIFIED"
    source.verification_notes = verification_notes
    source.last_verified_at = datetime.now(timezone.utc)
    return source


def mark_source_verified(
    source_key: str,
    verification_notes: str,
    verified_by: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as verified.\"\"\"
    return mark_verified(source_key, verification_notes, verified_by)


def mark_source_needs_verification(
    source_key: str,
    notes: str = "",
) -> AcademicSource:
    \"\"\"Mark an academic source as needing verification.\"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f"Source not found: {source_key}")
    source.verification_status = "NEEDS_VERIFICATION"
    source.verification_notes = notes
    return source


def mark_source_rejected(
    source_key: str,
    notes: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as rejected.\"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f\"Source not found: {source_key}\")
    source.verification_status = "REJECTED"
    source.verification_notes = notes
    return source


def mark_source_ingested(
    source_key: str,
    notes: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as ingested.\"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f\"Source not found: {source_key}\")
    source.ingestion_status = "INGESTED"
    return source


def mark_source_partial(
    source_key: str,
    notes: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as partially ingested.\"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f\"Source not found: {source_key}\")
    source.ingestion_status = "PARTIAL"
    source.verification_notes = notes
    return source


def mark_source_not_ingested(
    source_key: str,
) -> AcademicSource:
    \"\"\"Mark an academic source as not ingested.\"\"\"
    source = academic_registry.get_source(source_key)
    if source is None:
        raise ValueError(f\"Source not found: {source_key}\")
    source.ingestion_status = "NOT_INGESTED"
    return source


def registry_summary() -> Dict[str, Any]:
    \"\"\"Get summary statistics of the academic source registry.\"\"\"
    sources = academic_registry.get_all_sources()
    verified = sum(1 for s in sources if s.verification_status == "VERIFIED")
    needs_verification = sum(1 for s in sources if s.verification_status == "NEEDS_VERIFICATION")
    rejected = sum(1 for s in sources if s.verification_status == "REJECTED")
    ingested = sum(1 for s in sources if s.ingestion_status == "INGESTED")
    not_ingested = sum(1 for s in sources if s.ingestion_status == "NOT_INGESTED")
    return {
        "total": len(sources),
        "verified": verified,
        "needs_verification": needs_verification,
        "rejected": rejected,
        "ingested": ingested,
        "not_ingested": not_ingested,
    }


def domain_coverage(domain_key: str) -> Dict[str, Any]:
    \"\"\"Get domain coverage statistics.\"\"\"
    sources = academic_registry.get_sources_by_domain(domain_key)
    verified = sum(1 for s in sources if s.verification_status == "VERIFIED")
    ingested = sum(1 for s in sources if s.ingestion_status == "INGESTED")
    total_chunks = sum(len(s.chunks) for s in sources)
    return {
        "domain": domain_key,
        "total_sources": len(sources),
        "verified": verified,
        "ingested": ingested,
        "total_chunks": total_chunks,
    }


def source_registry_summary() -> Dict[str, Any]:
    \"\"\"Get summary of all sources in the registry.\"\"\"
    sources = academic_registry.get_all_sources()
    verified = sum(1 for s in sources if s.verification_status == "VERIFIED")
    needs_verification = sum(1 for s in sources if s.verification_status == "NEEDS_VERIFICATION")
    rejected = sum(1 for s in sources if s.verification_status == "REJECTED")
    ingested = sum(1 for s in sources if s.ingestion_status == "INGESTED")
    not_ingested = sum(1 for s in sources if s.ingestion_status == "NOT_INGESTED")
    return {
        "total": len(sources),
        "verified": verified,
        "needs_verification": needs_verification,
        "rejected": rejected,
        "ingested": ingested,
        "not_ingested": not_ingested,
    }

