import psycopg

from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "outputs" / "fraud_model_best.joblib"

model = joblib.load(MODEL_PATH)
FEATURES = list(model.feature_names_in_)
def save_prediction_to_db(amount, probability, prediction):
    try:
        risk_score = round(float(probability) * 100, 2)

        if risk_score >= 75:
            risk_level = "Critical"
        elif risk_score >= 50:
            risk_level = "High"
        elif risk_score >= 25:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        with psycopg.connect("dbname=creditsentinel") as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO transactions (
                        external_txn_ref, account_id, amount,
                        currency, transaction_time, channel, source_label
                    )
                    VALUES (
                        'CS-API-' || gen_random_uuid()::text,
                        1, %s, 'INR', NOW(), 'ONLINE', 'API'
                    )
                    RETURNING transaction_id
                    """,
                    (max(float(amount), 0),)
                )
                transaction_id = cur.fetchone()[0]

                cur.execute(
                    """
                    INSERT INTO model_predictions (
                        transaction_id, model_name, model_version,
                        fraud_probability, predicted_label
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING prediction_id
                    """,
                    (
                        transaction_id, "Random Forest", "v1",
                        probability, bool(prediction)
                    )
                )
                prediction_id = cur.fetchone()[0]

                cur.execute(
                    """
                    INSERT INTO risk_scores (
                        transaction_id, prediction_id,
                        fraud_component, anomaly_component,
                        rule_component, risk_score, risk_level
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING risk_score_id
                    """,
                    (
                        transaction_id, prediction_id,
                        risk_score, 0, 0, risk_score, risk_level
                    )
                )
                risk_score_id = cur.fetchone()[0]

                alert_id = None
                if risk_score >= 50:
                    severity = "CRITICAL" if risk_score >= 75 else "HIGH"
                    cur.execute(
                        """
                        INSERT INTO fraud_alerts (
                            transaction_id, risk_score_id, severity,
                            alert_status
                        )
                        VALUES (%s, %s, %s, 'OPEN')
                        RETURNING alert_id
                        """,
                        (transaction_id, risk_score_id, severity)
                    )
                    alert_id = cur.fetchone()[0]

        return {
            "transaction_id": transaction_id,
            "prediction_id": prediction_id,
            "risk_score_id": risk_score_id,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "alert_created": alert_id is not None,
            "alert_id": alert_id,
            "saved_to_database": True
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database save failed: {str(exc)}"
        )

app = FastAPI(
    title="CreditSentinel API",
    description="Credit card fraud risk prediction service",
    version="0.1.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)


class Transaction(BaseModel):
    features: dict[str, float]


@app.get("/")
def home():
    return {
        "project": "CreditSentinel",
        "status": "running",
        "model": "Random Forest"
    }


@app.get("/health")
def health():
    return {"status": "healthy", "model_loaded": True}

@app.get("/sample-transactions")
def sample_transactions():
    csv_path = BASE_DIR / "data" / "transactions.csv"

    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = pd.read_csv(csv_path)

    genuine = df[df["Class"] == 0].head(10)
    fraud = df[df["Class"] == 1].head(10)
    sample = pd.concat([genuine, fraud])

    transactions = []

    for idx, row in sample.iterrows():
        features = row.drop(labels=["Class"]).to_dict()

        transactions.append({
            "id": int(idx),
            "actual_class": int(row["Class"]),
            "amount": float(row["Amount"]),
            "features": {
                key: float(value) for key, value in features.items()
            }
        })

    return {"transactions": transactions}


@app.post("/predict")
def predict(transaction: Transaction):
    supplied = transaction.features
    missing = [f for f in FEATURES if f not in supplied]
    extra = [f for f in supplied if f not in FEATURES]

    if missing or extra:
        raise HTTPException(
            status_code=422,
            detail={
                "missing_features": missing,
                "unexpected_features": extra
            }
        )

    row = pd.DataFrame(
        [[supplied[f] for f in FEATURES]],
        columns=FEATURES
    )

    probability = float(model.predict_proba(row)[0][1])
    prediction = int(probability >= 0.5)

    db_result = save_prediction_to_db(
        amount=supplied["Amount"],
        probability=probability,
        prediction=prediction
    )

    return {
        "prediction": prediction,
        "label": "Fraud" if prediction else "Genuine",
        "fraud_probability": round(probability, 6),
        "risk_percent": round(probability * 100, 2),
        "threshold": 0.5,
        "database": db_result
    }


@app.get("/db-transactions")
def get_db_transactions():
    try:
        with psycopg.connect("dbname=creditsentinel") as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        t.transaction_id,
                        t.external_txn_ref,
                        t.amount,
                        t.currency,
                        t.transaction_time,
                        t.channel,
                        mp.fraud_probability,
                        mp.predicted_label,
                        rs.risk_score,
                        rs.risk_level,
                        fa.alert_id,
                        fa.severity,
                        fa.alert_status
                    FROM transactions t
                    LEFT JOIN model_predictions mp
                        ON mp.transaction_id = t.transaction_id
                    LEFT JOIN risk_scores rs
                        ON rs.transaction_id = t.transaction_id
                        AND rs.prediction_id = mp.prediction_id
                    LEFT JOIN fraud_alerts fa
                        ON fa.transaction_id = t.transaction_id
                        AND fa.risk_score_id = rs.risk_score_id
                    ORDER BY t.transaction_id DESC
                    LIMIT 100
                    """
                )
                records = cur.fetchall()

        return {
            "count": len(records),
            "transactions": [
                {
                    "id": row[0],
                    "reference": row[1],
                    "amount": float(row[2]),
                    "currency": row[3],
                    "transaction_time": row[4].isoformat() if row[4] else None,
                    "channel": row[5],
                    "fraud_probability": float(row[6]) if row[6] is not None else None,
                    "predicted_label": bool(row[7]) if row[7] is not None else None,
                    "risk_score": float(row[8]) if row[8] is not None else None,
                    "risk_level": row[9],
                    "alert_id": row[10],
                    "alert_severity": row[11],
                    "alert_status": row[12]
                }
                for row in records
            ]
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not load database transactions: {str(exc)}"
        )


@app.get("/analytics")
def get_analytics():
    try:
        df = pd.read_csv("data/transactions.csv")

        total = len(df)
        fraud_count = int((df["Class"] == 1).sum())
        genuine_count = int((df["Class"] == 0).sum())

        return {
            "total_transactions": total,
            "fraud_transactions": fraud_count,
            "genuine_transactions": genuine_count,
            "fraud_rate_percent": round(
                (fraud_count / total) * 100, 4
            ) if total else 0
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="Dataset not found at data/transactions.csv"
        )
