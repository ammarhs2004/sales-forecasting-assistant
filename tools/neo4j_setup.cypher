// =====================================================================
// Phase 1 - Neo4j Retail Knowledge Graph Setup
// Shared Retail World: 5 Stores, 3 Categories, 3 Suppliers, 8 Products, 4 Promotions
// Relationships: SELLS, BELONGS_TO, SUPPLIED_BY, ELIGIBLE_FOR, RUNS_PROMO
// =====================================================================

// 1. Clear existing retail demo nodes and relationships
MATCH (n)
WHERE n:Store OR n:Product OR n:Category OR n:Supplier OR n:Promotion
DETACH DELETE n;

// 2. Create Store nodes (5)
CREATE (:Store {id: 'S01', name: 'Cairo Downtown', city: 'Cairo', monthly_target_egp: 450000}),
       (:Store {id: 'S02', name: 'Maadi', city: 'Cairo', monthly_target_egp: 340000}),
       (:Store {id: 'S03', name: 'Nasr City', city: 'Cairo', monthly_target_egp: 390000}),
       (:Store {id: 'S04', name: 'Alexandria', city: 'Alexandria', monthly_target_egp: 360000}),
       (:Store {id: 'S05', name: 'Giza', city: 'Giza', monthly_target_egp: 300000});

// 3. Create Category nodes (3)
CREATE (:Category {name: 'Electronics', min_margin_pct: 12}),
       (:Category {name: 'Home Appliances', min_margin_pct: 15}),
       (:Category {name: 'Beverages', min_margin_pct: 20});

// 4. Create Supplier nodes (3)
CREATE (:Supplier {id: 'SUP01', name: 'TechSource EG', lead_time_days: 7, min_order_qty: 20}),
       (:Supplier {id: 'SUP02', name: 'Nile Appliances', lead_time_days: 10, min_order_qty: 15}),
       (:Supplier {id: 'SUP03', name: 'Delta Drinks', lead_time_days: 3, min_order_qty: 50});

// 5. Create Product nodes (8)
CREATE (:Product {id: 'P01', name: 'Wireless Earbuds', base_price: 1200.0}),
       (:Product {id: 'P02', name: 'Smart Watch', base_price: 2500.0}),
       (:Product {id: 'P03', name: 'Bluetooth Speaker', base_price: 1800.0}),
       (:Product {id: 'P04', name: 'Air Fryer', base_price: 3500.0}),
       (:Product {id: 'P05', name: 'Electric Kettle', base_price: 900.0}),
       (:Product {id: 'P06', name: 'Coffee Maker', base_price: 2800.0}),
       (:Product {id: 'P07', name: 'Orange Juice Pack', base_price: 120.0}),
       (:Product {id: 'P08', name: 'Sparkling Water Case', base_price: 150.0});

// 6. Create Promotion nodes (4)
CREATE (:Promotion {code: 'PROMO10', discount_pct: 10, description: '10% off standard discount', requires_manager_approval: false, approval_level: 'Store Supervisor'}),
       (:Promotion {code: 'PROMO20', discount_pct: 20, description: '20% off major campaign', requires_manager_approval: true, approval_level: 'Store Manager'}),
       (:Promotion {code: 'BUNDLE15', discount_pct: 15, description: '15% multi-item bundle', requires_manager_approval: false, approval_level: 'Store Supervisor'}),
       (:Promotion {code: 'CLEARANCE30', discount_pct: 30, description: '30% clearance, requires manager approval', requires_manager_approval: true, approval_level: 'Regional Manager'});

// 7. Link Products -> Categories (BELONGS_TO) and Suppliers (SUPPLIED_BY)
MATCH (p:Product), (c:Category {name: 'Electronics'}), (s:Supplier {name: 'TechSource EG'})
WHERE p.id IN ['P01', 'P02', 'P03']
CREATE (p)-[:BELONGS_TO]->(c),
       (p)-[:SUPPLIED_BY]->(s);

MATCH (p:Product), (c:Category {name: 'Home Appliances'}), (s:Supplier {name: 'Nile Appliances'})
WHERE p.id IN ['P04', 'P05', 'P06']
CREATE (p)-[:BELONGS_TO]->(c),
       (p)-[:SUPPLIED_BY]->(s);

MATCH (p:Product), (c:Category {name: 'Beverages'}), (s:Supplier {name: 'Delta Drinks'})
WHERE p.id IN ['P07', 'P08']
CREATE (p)-[:BELONGS_TO]->(c),
       (p)-[:SUPPLIED_BY]->(s);

// 8. Link Products -> Promotions (ELIGIBLE_FOR)
MATCH (p:Product), (pr:Promotion {code: 'PROMO10'})
WHERE p.id IN ['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08']
CREATE (p)-[:ELIGIBLE_FOR]->(pr);

MATCH (p:Product), (pr:Promotion {code: 'PROMO20'})
WHERE p.id IN ['P01', 'P02', 'P03', 'P04', 'P05', 'P06']
CREATE (p)-[:ELIGIBLE_FOR]->(pr);

MATCH (p:Product), (pr:Promotion {code: 'BUNDLE15'})
WHERE p.id IN ['P01', 'P03', 'P07', 'P08']
CREATE (p)-[:ELIGIBLE_FOR]->(pr);

MATCH (p:Product), (pr:Promotion {code: 'CLEARANCE30'})
WHERE p.id IN ['P02', 'P04', 'P06']
CREATE (p)-[:ELIGIBLE_FOR]->(pr);

// 9. Link Stores -> Products (SELLS)
MATCH (s:Store), (p:Product)
WHERE s.id IN ['S01', 'S03'] AND p.id IN ['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08']
CREATE (s)-[:SELLS]->(p);

MATCH (s:Store {id: 'S02'}), (p:Product)
WHERE p.id IN ['P01', 'P02', 'P04', 'P05', 'P06', 'P07', 'P08']
CREATE (s)-[:SELLS]->(p);

MATCH (s:Store {id: 'S04'}), (p:Product)
WHERE p.id IN ['P01', 'P02', 'P03', 'P04', 'P06', 'P07', 'P08']
CREATE (s)-[:SELLS]->(p);

MATCH (s:Store {id: 'S05'}), (p:Product)
WHERE p.id IN ['P01', 'P03', 'P05', 'P07', 'P08']
CREATE (s)-[:SELLS]->(p);

// 10. Link Stores -> Promotions (RUNS_PROMO)
MATCH (s:Store {id: 'S01'}), (pr:Promotion)
WHERE pr.code IN ['PROMO10', 'PROMO20', 'BUNDLE15']
CREATE (s)-[:RUNS_PROMO]->(pr);

MATCH (s:Store {id: 'S02'}), (pr:Promotion)
WHERE pr.code IN ['PROMO10', 'BUNDLE15']
CREATE (s)-[:RUNS_PROMO]->(pr);

MATCH (s:Store {id: 'S03'}), (pr:Promotion)
WHERE pr.code IN ['PROMO10', 'PROMO20', 'CLEARANCE30']
CREATE (s)-[:RUNS_PROMO]->(pr);

MATCH (s:Store {id: 'S04'}), (pr:Promotion)
WHERE pr.code IN ['PROMO10', 'BUNDLE15', 'CLEARANCE30']
CREATE (s)-[:RUNS_PROMO]->(pr);

MATCH (s:Store {id: 'S05'}), (pr:Promotion)
WHERE pr.code IN ['PROMO10', 'PROMO20']
CREATE (s)-[:RUNS_PROMO]->(pr);
