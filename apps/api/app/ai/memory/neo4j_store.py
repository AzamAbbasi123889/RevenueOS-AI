from __future__ import annotations

from typing import Any


ALLOWED_LABELS = {"Company", "Person", "Lead", "Industry", "Technology", "Product", "Service", "PainPoint", "Opportunity", "Campaign", "Deal", "Meeting", "Interaction", "Document"}
ALLOWED_RELATIONSHIPS = {"WORKS_AT", "OPERATES_IN", "USES_TECHNOLOGY", "HAS_PAIN_POINT", "OFFERS_SERVICE", "PARTICIPATED_IN", "CONTACTED_BY", "INTERESTED_IN", "ASSOCIATED_WITH", "HAS_OPPORTUNITY", "MENTIONED_IN", "SIMILAR_TO"}


class Neo4jMemoryStore:
    """Workspace-scoped Neo4j adapter. Neo4j driver is optional until configured."""

    def __init__(self, uri: str, username: str, password: str):
        try:
            from neo4j import GraphDatabase
        except ImportError as exc:
            raise RuntimeError("Install the 'neo4j' optional dependency to use graph memory") from exc
        self._driver = GraphDatabase.driver(uri, auth=(username, password))

    def close(self) -> None:
        self._driver.close()

    def upsert_entity(self, workspace_id: str, label: str, entity_id: str, properties: dict[str, Any]) -> None:
        if label not in ALLOWED_LABELS:
            raise ValueError("Unsupported graph node label")
        safe = {k: v for k, v in properties.items() if k in {"name", "title", "industry", "country", "url", "summary", "updated_at"}}
        query = f"MERGE (n:{label} {{workspace_id: $workspace_id, entity_id: $entity_id}}) SET n += $properties RETURN n.entity_id AS id"
        with self._driver.session() as session:
            session.run(query, workspace_id=workspace_id, entity_id=entity_id, properties=safe).consume()

    def relate(self, workspace_id: str, from_label: str, from_id: str, relationship: str, to_label: str, to_id: str) -> None:
        if from_label not in ALLOWED_LABELS or to_label not in ALLOWED_LABELS or relationship not in ALLOWED_RELATIONSHIPS:
            raise ValueError("Unsupported graph label or relationship")
        query = (
            f"MATCH (a:{from_label} {{workspace_id: $workspace_id, entity_id: $from_id}}) "
            f"MATCH (b:{to_label} {{workspace_id: $workspace_id, entity_id: $to_id}}) "
            f"MERGE (a)-[r:{relationship} {{workspace_id: $workspace_id}}]->(b) RETURN count(r) AS relationships"
        )
        with self._driver.session() as session:
            session.run(query, workspace_id=workspace_id, from_id=from_id, to_id=to_id).consume()

    def find_related(self, workspace_id: str, entity_id: str, limit: int = 25) -> list[dict]:
        query = (
            "MATCH (n {workspace_id: $workspace_id, entity_id: $entity_id})-[r]-(m {workspace_id: $workspace_id}) "
            "RETURN labels(m) AS labels, m.entity_id AS id, m.name AS name, type(r) AS relationship LIMIT $limit"
        )
        with self._driver.session() as session:
            return [record.data() for record in session.run(query, workspace_id=workspace_id, entity_id=entity_id, limit=max(1, min(limit, 100)))]
