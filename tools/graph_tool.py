"""
Phase 1 - Neo4j Graph Query Tool
Exposes query_retail_graph(query_type, entity_id) using safe, parameterized read-only
Cypher queries (the LLM never writes raw Cypher). Always returns a clean JSON string.
"""

import json
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# Fixed, read-only parameterized Cypher templates
CYPHER_QUERIES = {
    "product_details": """
        MATCH (p:Product)
        WHERE toLower(p.id) = toLower($entity_id) OR toLower(p.name) = toLower($entity_id)
        OPTIONAL MATCH (p)-[:BELONGS_TO]->(c:Category)
        OPTIONAL MATCH (p)-[:SUPPLIED_BY]->(sup:Supplier)
        OPTIONAL MATCH (p)-[:ELIGIBLE_FOR]->(pr:Promotion)
        RETURN p.id AS product_id,
               p.name AS product_name,
               p.base_price AS base_price_egp,
               c.name AS category,
               c.min_margin_pct AS min_margin_pct,
               sup.name AS supplier_name,
               sup.lead_time_days AS supplier_lead_time_days,
               sup.min_order_qty AS supplier_min_order_qty,
               collect(DISTINCT {
                   code: pr.code,
                   discount_pct: pr.discount_pct,
                   requires_manager_approval: pr.requires_manager_approval,
                   approval_level: pr.approval_level
               }) AS eligible_promotions
    """,

    "store_info": """
        MATCH (s:Store)
        WHERE toLower(s.id) = toLower($entity_id) OR toLower(s.name) = toLower($entity_id)
        OPTIONAL MATCH (s)-[:SELLS]->(p:Product)
        OPTIONAL MATCH (s)-[:RUNS_PROMO]->(pr:Promotion)
        RETURN s.id AS store_id,
               s.name AS store_name,
               s.city AS city,
               s.monthly_target_egp AS monthly_target_egp,
               collect(DISTINCT {product_id: p.id, product_name: p.name}) AS products_sold,
               collect(DISTINCT {code: pr.code, discount_pct: pr.discount_pct}) AS active_promotions
    """,

    "promotion_details": """
        MATCH (pr:Promotion)
        WHERE toLower(pr.code) = toLower($entity_id)
        OPTIONAL MATCH (p:Product)-[:ELIGIBLE_FOR]->(pr)
        OPTIONAL MATCH (s:Store)-[:RUNS_PROMO]->(pr)
        RETURN pr.code AS promo_code,
               pr.discount_pct AS discount_pct,
               pr.description AS description,
               pr.requires_manager_approval AS requires_manager_approval,
               pr.approval_level AS approval_level,
               collect(DISTINCT {product_id: p.id, product_name: p.name}) AS eligible_products,
               collect(DISTINCT {store_id: s.id, store_name: s.name}) AS stores_running_promo
    """,

    "supplier_products": """
        MATCH (sup:Supplier)
        WHERE toLower(sup.id) = toLower($entity_id) OR toLower(sup.name) = toLower($entity_id)
        OPTIONAL MATCH (p:Product)-[:SUPPLIED_BY]->(sup)
        OPTIONAL MATCH (p)-[:BELONGS_TO]->(c:Category)
        RETURN sup.id AS supplier_id,
               sup.name AS supplier_name,
               sup.lead_time_days AS lead_time_days,
               sup.min_order_qty AS min_order_qty,
               collect(DISTINCT {
                   product_id: p.id,
                   product_name: p.name,
                   category: c.name,
                   base_price_egp: p.base_price
               }) AS supplied_products
    """,
}

VALID_ENTITY_HINTS = {
    "product_details": "Valid products: P01..P08 (e.g., 'P01' or 'Wireless Earbuds')",
    "store_info": "Valid stores: S01..S05 (e.g., 'S01' or 'Cairo Downtown')",
    "promotion_details": "Valid promotions: PROMO10, PROMO20, BUNDLE15, CLEARANCE30",
    "supplier_products": "Valid suppliers: TechSource EG, Nile Appliances, Delta Drinks (or SUP01..SUP03)",
}


def query_retail_graph(query_type: str, entity_id: str) -> str:
    """Runs a safe, parameterized read-only Neo4j query and returns a JSON string."""
    try:
        q_type = str(query_type).strip().lower() if query_type is not None else ""
        ent_id = str(entity_id).strip() if entity_id is not None else ""

        # 1. Validate query_type and entity_id before opening a database connection
        if q_type not in CYPHER_QUERIES:
            return json.dumps({
                "status": "error",
                "error": (
                    f"Invalid query_type '{query_type}'. "
                    f"Allowed options: {list(CYPHER_QUERIES.keys())}"
                ),
            })

        if not ent_id:
            return json.dumps({
                "status": "error",
                "error": f"entity_id cannot be empty. {VALID_ENTITY_HINTS[q_type]}",
            })

        # 2. Read Neo4j connection settings from environment
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        username = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "")

        if not password or password == "your_neo4j_password_here":
            return json.dumps({
                "status": "error",
                "error": "Neo4j credentials not configured in .env (NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD).",
            })

        # 3. Execute read-only parameterized Cypher query
        cypher = CYPHER_QUERIES[q_type]
        with GraphDatabase.driver(uri, auth=(username, password)) as driver:
            with driver.session() as session:
                result = session.run(cypher, entity_id=ent_id)
                record = result.single()

        if record is None:
            return json.dumps({
                "status": "error",
                "error": f"No entity found matching '{entity_id}' for '{q_type}'. {VALID_ENTITY_HINTS[q_type]}",
            })

        return json.dumps({
            "status": "ok",
            "query_type": q_type,
            "entity_id": ent_id,
            "data": record.data(),
        })

    except Exception as e:
        return json.dumps({
            "status": "error",
            "error": f"Neo4j query failed: {str(e)}",
        })
