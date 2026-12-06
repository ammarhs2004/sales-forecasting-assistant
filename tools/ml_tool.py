"""
Phase 1 - ML Prediction Tool
Loads artifacts/sales_model.joblib and exposes predict_sales() with strict input validation.
Always returns a clean JSON string and never crashes on bad inputs.
"""

import json
import os
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "artifacts", "sales_model.joblib")

# Shared Retail World lookup tables for input validation
VALID_STORES = {
    "S01": "Cairo Downtown",
    "S02": "Maadi",
    "S03": "Nasr City",
    "S04": "Alexandria",
    "S05": "Giza",
}

PRODUCT_INFO = {
    "P01": {"name": "Wireless Earbuds", "category": "Electronics"},
    "P02": {"name": "Smart Watch", "category": "Electronics"},
    "P03": {"name": "Bluetooth Speaker", "category": "Electronics"},
    "P04": {"name": "Air Fryer", "category": "Home Appliances"},
    "P05": {"name": "Electric Kettle", "category": "Home Appliances"},
    "P06": {"name": "Coffee Maker", "category": "Home Appliances"},
    "P07": {"name": "Orange Juice Pack", "category": "Beverages"},
    "P08": {"name": "Sparkling Water Case", "category": "Beverages"},
}

# Cache model in memory after the first call so we do not reload disk every time
_LOADED_MODEL = None


def _get_model():
    """Loads the saved scikit-learn pipeline from disk once."""
    global _LOADED_MODEL
    if _LOADED_MODEL is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                f"Model file not found at {MODEL_PATH}. Please run tools/train_ml.py first."
            )
        _LOADED_MODEL = joblib.load(MODEL_PATH)
    return _LOADED_MODEL


def predict_sales(
    store_id: str,
    product_id: str,
    month: int,
    price: float,
    promo_active: int,
    discount_pct: float,
    holiday: int = 0,
) -> str:
    """Predicts monthly sales revenue (EGP) for a store and product scenario."""
    try:
        # Normalize string IDs
        store_code = str(store_id).strip().upper()
        product_code = str(product_id).strip().upper()

        # 1. Validate store_id and product_id
        if store_code not in VALID_STORES:
            return json.dumps({
                "status": "error",
                "error": f"Unknown store_id '{store_id}'. Valid stores: {list(VALID_STORES.keys())}",
            })

        if product_code not in PRODUCT_INFO:
            return json.dumps({
                "status": "error",
                "error": f"Unknown product_id '{product_id}'. Valid products: {list(PRODUCT_INFO.keys())}",
            })

        # 2. Convert and validate numeric fields
        month_val = int(month)
        if month_val < 1 or month_val > 12:
            return json.dumps({
                "status": "error",
                "error": f"Invalid month '{month}'. Month must be between 1 and 12.",
            })

        price_val = float(price)
        if price_val <= 0:
            return json.dumps({
                "status": "error",
                "error": f"Invalid price '{price}'. Price must be greater than 0.",
            })

        promo_val = int(promo_active)
        if promo_val not in (0, 1):
            return json.dumps({
                "status": "error",
                "error": f"Invalid promo_active '{promo_active}'. Must be 0 or 1.",
            })

        discount_val = float(discount_pct)
        if discount_val < 0 or discount_val > 100:
            return json.dumps({
                "status": "error",
                "error": f"Invalid discount_pct '{discount_pct}'. Must be between 0 and 100.",
            })

        holiday_val = int(holiday)
        if holiday_val not in (0, 1):
            return json.dumps({
                "status": "error",
                "error": f"Invalid holiday '{holiday}'. Must be 0 or 1.",
            })

        # 3. Build single-row DataFrame matching training columns
        category = PRODUCT_INFO[product_code]["category"]
        input_df = pd.DataFrame([{
            "store_id": store_code,
            "product_id": product_code,
            "category": category,
            "month": month_val,
            "price": price_val,
            "promo_active": promo_val,
            "discount_pct": discount_val,
            "holiday": holiday_val,
        }])

        # 4. Run prediction
        model = _get_model()
        predicted_revenue = float(model.predict(input_df)[0])

        return json.dumps({
            "status": "ok",
            "store_id": store_code,
            "store_name": VALID_STORES[store_code],
            "product_id": product_code,
            "product_name": PRODUCT_INFO[product_code]["name"],
            "category": category,
            "month": month_val,
            "price": price_val,
            "promo_active": promo_val,
            "discount_pct": discount_val,
            "holiday": holiday_val,
            "predicted_sales_revenue_egp": round(predicted_revenue, 2),
        })

    except Exception as e:
        return json.dumps({
            "status": "error",
            "error": f"ML prediction failed: {str(e)}",
        })
