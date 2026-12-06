"""
Phase 1 - Independent Tool Verification Script
Tests valid AND invalid calls against all three tools independently:
1. ML Tool (predict_sales)
2. ChromaDB RAG Tool (search_sales_docs)
3. Neo4j Graph Tool (query_retail_graph)
"""

import json
from tools.ml_tool import predict_sales
from tools.rag_tool import search_sales_docs
from tools.graph_tool import query_retail_graph


def print_result(label: str, raw_json: str):
    """Pretty-prints the JSON string returned by any tool."""
    print(f"\n--- {label} ---")
    parsed = json.loads(raw_json)  # Also verifies output is 100% valid JSON
    print(json.dumps(parsed, indent=2))


def run_all_tests():
    print("====================================================")
    print("1. TESTING ML TOOL (predict_sales)")
    print("====================================================")

    # Valid ML calls
    print_result(
        "VALID ML #1: S01 Cairo Downtown, P04 Air Fryer, Nov Holiday + 20% Promo",
        predict_sales("S01", "P04", month=11, price=3500.0, promo_active=1, discount_pct=20.0, holiday=1),
    )
    print_result(
        "VALID ML #2: S04 Alexandria, P07 Orange Juice Pack, July Summer + 15% Promo",
        predict_sales("S04", "P07", month=7, price=120.0, promo_active=1, discount_pct=15.0, holiday=0),
    )

    # Invalid ML calls
    print_result(
        "INVALID ML #1: Unknown Store ID (S99)",
        predict_sales("S99", "P01", month=5, price=1200.0, promo_active=0, discount_pct=0.0),
    )
    print_result(
        "INVALID ML #2: Month Outside 1-12 (month=15)",
        predict_sales("S01", "P01", month=15, price=1200.0, promo_active=0, discount_pct=0.0),
    )
    print_result(
        "INVALID ML #3: Negative Price (price=-100)",
        predict_sales("S01", "P01", month=5, price=-100.0, promo_active=0, discount_pct=0.0),
    )
    print_result(
        "INVALID ML #4: Discount Outside 0-100 (discount_pct=120)",
        predict_sales("S01", "P01", month=5, price=1200.0, promo_active=1, discount_pct=120.0),
    )

    print("\n====================================================")
    print("2. TESTING CHROMADB RAG TOOL (search_sales_docs)")
    print("====================================================")

    # Valid RAG calls
    print_result(
        "VALID RAG #1: Discount approval tiers and Regional Manager rules",
        search_sales_docs("Which discounts require Regional Manager approval?", top_k=2),
    )
    print_result(
        "VALID RAG #2: Supplier lead times and minimum order quantities",
        search_sales_docs("lead time and minimum order quantity for Nile Appliances", top_k=2),
    )

    # Invalid RAG calls
    print_result(
        "INVALID RAG #1: Empty search query",
        search_sales_docs("   ", top_k=3),
    )
    print_result(
        "INVALID RAG #2: Out-of-range top_k (top_k=0)",
        search_sales_docs("summer beverage peak", top_k=0),
    )

    print("\n====================================================")
    print("3. TESTING NEO4J GRAPH TOOL (query_retail_graph)")
    print("====================================================")

    # Valid Graph calls (Note: returns helpful config JSON if Neo4j is not running yet)
    print_result(
        "VALID GRAPH #1: Product Details (P04)",
        query_retail_graph("product_details", "P04"),
    )
    print_result(
        "VALID GRAPH #2: Store Info (S01)",
        query_retail_graph("store_info", "S01"),
    )
    print_result(
        "VALID GRAPH #3: Promotion Details (CLEARANCE30)",
        query_retail_graph("promotion_details", "CLEARANCE30"),
    )
    print_result(
        "VALID GRAPH #4: Supplier Products (TechSource EG)",
        query_retail_graph("supplier_products", "TechSource EG"),
    )

    # Invalid Graph calls
    print_result(
        "INVALID GRAPH #1: Unsupported query_type",
        query_retail_graph("raw_cypher_hack", "S01"),
    )
    print_result(
        "INVALID GRAPH #2: Unknown entity_id (P999)",
        query_retail_graph("product_details", "P999"),
    )


if __name__ == "__main__":
    run_all_tests()
