import os
import logging
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select

from .models import Company, Lead


def sync_graph(db):
    uri = os.getenv("NEO4J_URI", "")
    if not uri.startswith("neo4j+s://"):
        return
    rows = db.execute(select(Lead, Company).join(
        Company, Company.id == Lead.company_id
    ).where(Lead.is_synthetic.is_(False), Company.is_synthetic.is_(False)))
    records = [dict(workspace=lead.workspace_id, id=lead.id, company=company.id,
                    domain=company.domain, score=lead.score, contact=lead.contact_id)
               for lead, company in rows]
    if not records:
        return
    statement = """
    UNWIND $records AS row
    MERGE (c:Company {workspace:row.workspace, id:row.company})
    SET c.domain=row.domain
    MERGE (l:Lead {workspace:row.workspace, id:row.id})
    SET l.score=row.score
    MERGE (l)-[:FOR_COMPANY]->(c)
    FOREACH (_ IN CASE WHEN row.contact IS NULL THEN [] ELSE [1] END |
      MERGE (p:Contact {workspace:row.workspace, id:row.contact})
      MERGE (l)-[:HAS_CONTACT]->(p))
    RETURN count(l)
    """
    endpoint = f"https://{urlsplit(uri).hostname}/db/{os.environ['NEO4J_DATABASE']}/query/v2"
    try:
        result = httpx.post(endpoint, auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
                            json={"statement": statement, "parameters": {"records": records}}, timeout=10)
        result.raise_for_status()
        print("Neo4j synced", result.json()["data"]["values"][0][0], flush=True)
    except (httpx.HTTPError, ValueError, KeyError):
        logging.exception("Neo4j sync failed")
