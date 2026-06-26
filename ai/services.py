from langchain_core.prompts import ChatPromptTemplate
from ai.llm import get_llm
from ai.prompts import ENRICHMENT_SYSTEM_PROMPT, RISK_SYSTEM_PROMPT, REPORT_SYSTEM_PROMPT,QUERY_SYSTEM_PROMPT
from ai_schemas import (
    AssetAnalysisInput,
    EnrichResponse,
    RiskResponse,
    ReportResponse,
    QueryModeOutput
)
from database.models import Asset
from sqlalchemy.orm import Session
from datetime import datetime
from database.models import Asset, Relationship


# Classify a single asset by environment, category, and criticality using the LLM
def enrich_asset(asset: AssetAnalysisInput) -> EnrichResponse:
    llm = get_llm().with_structured_output(EnrichResponse)

    prompt = ChatPromptTemplate.from_messages([
        ("system", ENRICHMENT_SYSTEM_PROMPT),
        ("human", "Analyze and enrich this asset:\n{asset}")
    ])

    chain = prompt | llm
    return chain.invoke({"asset": asset.model_dump()})


# Assess the security risk for a single asset or a group of assets using the LLM
def assess_risk(asset: AssetAnalysisInput = None, assets: list[AssetAnalysisInput] = None) -> RiskResponse:
    llm = get_llm().with_structured_output(RiskResponse)

    payload = asset.model_dump() if asset else [a.model_dump() for a in assets]

    prompt = ChatPromptTemplate.from_messages([
        ("system", RISK_SYSTEM_PROMPT),
        ("human", "Assess risk for this input:\n{payload}")
    ])

    chain = prompt | llm
    return chain.invoke({"payload": payload})


# Generate a human-readable inventory and risk report for one or more assets using the LLM
def generate_report(asset: AssetAnalysisInput = None, assets: list[AssetAnalysisInput] = None) -> ReportResponse:
    llm = get_llm().with_structured_output(ReportResponse)

    payload = asset.model_dump() if asset else [a.model_dump() for a in assets]

    prompt = ChatPromptTemplate.from_messages([
        ("system", REPORT_SYSTEM_PROMPT),
        ("human", "Generate a report for this input:\n{payload}")
    ])

    chain = prompt | llm
    return chain.invoke({"payload": payload})

# Translate a natural-language question into structured asset query filters using the LLM
def translate_query(question: str) -> QueryModeOutput:
    llm = get_llm().with_structured_output(QueryModeOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system", QUERY_SYSTEM_PROMPT),
        ("human", "Translate this request into asset filters:\n{question}")
    ])

    chain = prompt | llm
    return chain.invoke({"question": question})

# Query the database using structured filters and return matching assets as a list of dicts
def run_asset_query(db: Session, filters) -> list[dict]:
    query = db.query(Asset)

    if filters.type:
        query = query.filter(Asset.type == filters.type)

    if filters.status:
        query = query.filter(Asset.status == filters.status)

    if filters.tag:
        query = query.filter(Asset.tags.any(filters.tag))

    if filters.value_contains:
        query = query.filter(Asset.value.ilike(f"%{filters.value_contains}%"))

    results = query.all()

    filtered_results = []
    for asset in results:
        if filters.metadata_contains:
            ok = True
            for key, value in filters.metadata_contains.items():
                if not asset.metadata_ or asset.metadata_.get(key) != value:
                    ok = False
                    break
            if not ok:
                continue

        filtered_results.append({
            "id": asset.id,
            "type": asset.type,
            "value": asset.value,
            "status": asset.status,
            "source": asset.source,
            "tags": asset.tags,
            "metadata": asset.metadata_
        })

    return filtered_results

# Check if a given asset is a certificate with an expired expiry date
def is_expired_certificate(asset: Asset) -> bool:
    if asset.type != "certificate":
        return False

    if not asset.metadata_:
        return False

    expires = asset.metadata_.get("expires")
    if not expires:
        return False

    try:
        expires_dt = datetime.fromisoformat(expires)
        return expires_dt < datetime.utcnow()
    except Exception:
        return False
    
# Find all expired certificates that are linked via 'covers' to a production subdomain
def get_expired_certs_on_prod_subdomains(db: Session) -> list[dict]:
    results = []

    relationships = db.query(Relationship).filter(Relationship.rel_type == "covers").all()

    for rel in relationships:
        cert = db.query(Asset).filter(Asset.id == rel.source_asset_id).first()
        subdomain = db.query(Asset).filter(Asset.id == rel.target_asset_id).first()

        if not cert or not subdomain:
            continue

        if cert.type != "certificate":
            continue

        if subdomain.type != "subdomain":
            continue

        if not subdomain.tags or "prod" not in subdomain.tags:
            continue

        if not is_expired_certificate(cert):
            continue

        results.append({
            "certificate": {
                "id": cert.id,
                "type": cert.type,
                "value": cert.value,
                "status": cert.status,
                "source": cert.source,
                "tags": cert.tags,
                "metadata": cert.metadata_
            },
            "subdomain": {
                "id": subdomain.id,
                "type": subdomain.type,
                "value": subdomain.value,
                "status": subdomain.status,
                "source": subdomain.source,
                "tags": subdomain.tags,
                "metadata": subdomain.metadata_
            },
            "relationship": "covers"
        })

    return results

# Check if the user's question is specifically asking about expired certs on production subdomains
def is_expired_certs_on_prod_subdomains_question(question: str) -> bool:
    q = question.lower()
    return (
        "expired" in q
        and "certificate" in q
        and "production subdomain" in q
    ) or (
        "expired" in q
        and "certificates" in q
        and "production subdomains" in q
    )    

# Fetch all expired certificates from the database
def get_expired_certificates(db: Session) -> list[dict]:
    certificates = db.query(Asset).filter(Asset.type == "certificate").all()

    results = []
    for cert in certificates:
        if is_expired_certificate(cert):
            results.append({
                "id": cert.id,
                "type": cert.type,
                "value": cert.value,
                "status": cert.status,
                "source": cert.source,
                "tags": cert.tags,
                "metadata": cert.metadata_
            })

    return results

# Check if the user's question is generally asking about expired certificates
def is_expired_certificates_question(question: str) -> bool:
    q = question.lower()
    return "expired" in q and ("certificate" in q or "certificates" in q)

# Route the query to the right handler based on the question type, falling back to LLM-based filtering
def handle_query_mode(db: Session, question: str):
    if is_expired_certs_on_prod_subdomains_question(question):
        return get_expired_certs_on_prod_subdomains(db)

    if is_expired_certificates_question(question):
        return get_expired_certificates(db)

    structured_query = translate_query(question)
    return run_asset_query(db, structured_query.filters)
