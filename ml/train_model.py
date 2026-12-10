
import os
import json
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    average_precision_score,
    roc_auc_score
)

DATA_PATH = "data/transactions.csv"
OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("Loading dataset...")
df = pd.read_csv(DATA_PATH)

X = df.drop(columns=["Class"])
y = df["Class"]

# Keep the class distribution similar in both splits.
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# Scaling is fitted only on training data.
model = Pipeline([
    ("scaler", StandardScaler()),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42
    ))
])

print("Training Logistic Regression...")
model.fit(X_train, y_train)

predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

print("\n=== CLASSIFICATION REPORT ===")
report = classification_report(
    y_test, predictions,
    target_names=["Genuine", "Fraud"],
    zero_division=0,
    output_dict=True
)
print(classification_report(
    y_test, predictions,
    target_names=["Genuine", "Fraud"],
    zero_division=0
))

print("Confusion matrix:")
print(confusion_matrix(y_test, predictions))

metrics = {
    "average_precision": float(
        average_precision_score(y_test, probabilities)
    ),
    "roc_auc": float(roc_auc_score(y_test, probabilities)),
    "fraud_precision": float(report["Fraud"]["precision"]),
    "fraud_recall": float(report["Fraud"]["recall"]),
    "fraud_f1": float(report["Fraud"]["f1-score"]),
    "test_transactions": int(len(y_test))
}

joblib.dump(model, f"{OUTPUT_DIR}/fraud_model.joblib")

with open(f"{OUTPUT_DIR}/model_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

print("\n=== SAVED RESULTS ===")
print(json.dumps(metrics, indent=2))
print(f"\nModel saved to {OUTPUT_DIR}/fraud_model.joblib")
