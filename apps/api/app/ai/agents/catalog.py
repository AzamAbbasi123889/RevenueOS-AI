from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class AgentSpec:
    key: str
    name: str
    responsibility: str
    allowed_tools: tuple[str, ...]
    timeout_seconds: int = 45
    max_retries: int = 2
    token_budget: int = 2500
    prompt_version: str = "v1"
    requires_human_approval: bool = False


AGENT_CATALOG: tuple[AgentSpec, ...] = (
    AgentSpec("supervisor", "Supervisor Agent", "Plan bounded tasks, route agents, enforce the execution budget and permissions.", ("plan_objective", "read_workspace_context"), 30, 1, 1800),
    AgentSpec("discovery", "Company Discovery Agent", "Find and normalize candidate organizations from enabled search providers.", ("search_companies", "normalize_domain", "deduplicate_company"), 60, 2, 3000),
    AgentSpec("research", "Research Agent", "Extract source-backed company facts while marking assumptions and unknowns.", ("fetch_public_website", "extract_company_facts"), 90, 2, 4000),
    AgentSpec("enrichment", "Enrichment Agent", "Resolve permitted business contacts and record verification provenance.", ("lookup_business_contact", "verify_contact"), 45, 1, 2000),
    AgentSpec("qualification", "Qualification Agent", "Prepare evidence for deterministic ICP scoring and explain missing factors.", ("read_company_facts", "calculate_lead_score"), 45, 1, 2000),
    AgentSpec("business_intelligence", "Business Intelligence Agent", "Identify plausible business needs as hypotheses tied to source evidence.", ("retrieve_company_research", "retrieve_knowledge"), 60, 1, 2500),
    AgentSpec("copywriting", "Copywriting Agent", "Draft concise personalized outreach from verified facts and approved playbooks.", ("retrieve_knowledge", "create_email_draft"), 45, 1, 2200, requires_human_approval=True),
    AgentSpec("quality_assurance", "Quality Assurance Agent", "Detect unsupported claims, unsafe personalization, policy violations and missing citations.", ("validate_email_draft", "verify_citations"), 45, 1, 1800),
    AgentSpec("reply_classifier", "Reply Classification Agent", "Classify inbound communication and extract explicit requested actions.", ("read_message", "classify_reply"), 30, 1, 1200),
    AgentSpec("crm", "CRM Agent", "Propose workspace-scoped CRM changes and execute only authorized operations.", ("read_crm", "propose_crm_update"), 45, 1, 1800, requires_human_approval=True),
    AgentSpec("analytics", "Analytics Agent", "Summarize measured workspace metrics and identify data-supported trends.", ("query_analytics", "explain_metric"), 60, 1, 2400),
    AgentSpec("knowledge", "Knowledge Agent", "Retrieve workspace-authorized documents and answer with source references.", ("search_knowledge", "read_document_chunk"), 45, 1, 2400),
)


def get_agent_catalog() -> list[dict]:
    return [asdict(item) | {"allowed_tools": list(item.allowed_tools)} for item in AGENT_CATALOG]
