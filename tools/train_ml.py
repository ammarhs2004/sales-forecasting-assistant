"""
Phase 1 - ML Model Training Script
Loads data/sales_history.csv, trains a OneHotEncoder + RandomForestRegressor pipeline
to predict sales_revenue, prints R2 and MAE metrics, and saves artifacts/sales_model.joblib.
"""

import os
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "sales_history.csv")
MODEL_PATH = os.path.join(BASE_DIR, "artifacts", "sales_model.joblib")


def train_model():
    # 1. Load historical sales data
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"Dataset not found at {CSV_PATH}. Run data/generate_data.py first.")

    df = pd.read_csv(CSV_PATH)

    # 2. Define features (X) and target (y)
    # Note: units_sold is excluded from X because future units sold are unknown at forecast time
    categorical_cols = ["store_id", "product_id", "category"]
    numeric_cols = ["month", "price", "promo_active", "discount_pct", "holiday"]
    feature_cols = categorical_cols + numeric_cols

    X = df[feature_cols]
    y = df["sales_revenue"]

    # 3. Split into 80% training and 20% testing sets
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # 4. Build preprocessing + regression pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
            ("num", "passthrough", numeric_cols),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", RandomForestRegressor(n_estimators=100, random_state=42)),
        ]
    )

    # 5. Train the model and evaluate on the test set
    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)

    r2 = r2_score(y_test, predictions)
    mae = mean_absolute_error(y_test, predictions)

    print("=== Sales Forecasting ML Evaluation ===")
    print(f"Test R2 Score : {r2:.4f}")
    print(f"Test MAE (EGP): {mae:.2f}")

    # 6. Save trained pipeline to artifacts/sales_model.joblib
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    print(f"Saved trained model -> {MODEL_PATH}")


if __name__ == "__main__":
    train_model()
