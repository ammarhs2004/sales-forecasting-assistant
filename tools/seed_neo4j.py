"""
Phase 1 - Neo4j Database Seeder
Reads tools/neo4j_setup.cypher and executes each statement via the official neo4j driver.
"""

import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CYPHER_PATH = os.path.join(BASE_DIR, "tools", "neo4j_setup.cypher")

load_dotenv(os.path.join(BASE_DIR, ".env"))


def seed_neo4j():
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "")

    if not password or password == "your_neo4j_password_here":
        raise ValueError(
            "NEO4J_PASSWORD is not set. Create a .env file from .env.example with your Neo4j credentials."
        )

    with open(CYPHER_PATH, mode="r", encoding="utf-8") as f:
        raw_script = f.read()

    # Remove single-line // comments and split script by semicolon into individual queries
    clean_lines = [
        line for line in raw_script.splitlines()
        if not line.strip().startswith("//")
    ]
    statements = [
        stmt.strip() for stmt in "\n".join(clean_lines).split(";")
        if stmt.strip()
    ]

    with GraphDatabase.driver(uri, auth=(username, password)) as driver:
        driver.verify_connectivity()
        with driver.session() as session:
            for idx, stmt in enumerate(statements, start=1):
                session.run(stmt)
                print(f"Executed Cypher statement {idx}/{len(statements)}")

    print("Neo4j retail knowledge graph seeded successfully!")


if __name__ == "__main__":
    seed_neo4j()
