# CreditSentinel
### AI-Powered Credit Card Fraud Detection and Risk Monitoring System

CreditSentinel is a machine-learning-based prototype for detecting potentially fraudulent credit card transactions, estimating fraud probability, assigning risk levels, and storing prediction records in PostgreSQL.

The project combines a Python machine learning pipeline, a FastAPI backend, a PostgreSQL database, and a browser-based dashboard.

> **Project status:** Academic/research prototype. Some dashboard sections use illustrative demo data. It is not a production banking system and should not be used for real financial decisions.

## Features

- Exploratory data analysis, including missing-value checks and class distribution visualisation.
- Logistic Regression baseline and Random Forest model comparison.
- Fraud probability prediction through a FastAPI endpoint.
- Risk scoring from predicted fraud probability.
- Four risk levels: Low, Medium, High and Critical.
- Automatic fraud-alert record creation for high-risk predictions.
- PostgreSQL storage for transactions, predictions, risk scores and alerts.
- Dashboard integration with API-backed analytics, model testing and database transactions.
- Dashboard views for overview, transactions, fraud alerts, investigations and model insights.

Some dashboard tables and investigation actions remain demonstrative and are not fully connected to persistent backend workflows.

## Tech Stack

| Component | Technologies |
|---|---|
| Programming language | Python |
| Machine learning | scikit-learn |
| Data processing | pandas |
| Visualisation | Matplotlib |
| Backend | FastAPI, Uvicorn |
| Database | PostgreSQL, Psycopg |
| Frontend | HTML, CSS, JavaScript |
| Model persistence | Joblib |

## Architecture

The current implementation follows this flow:

```mermaid
flowchart TD
    A[Transaction Dataset: CSV] --> B[FastAPI Backend]
    A --> C[Dataset Analytics]
    B --> D[Trained Random Forest Model]
    D --> E[Fraud Probability Prediction]
    E --> F[Risk Scoring]
    F --> G[PostgreSQL Database]
    B --> H[Sample Transaction Endpoint]
    B --> I[Prediction Endpoint]
    B --> J[Database Transactions Endpoint]
    C --> K[Analytics Endpoint]
    H --> L[HTML / CSS / JavaScript Dashboard]
    I --> L
    J --> L
    K --> L
    L --> M[Overview and Model Testing]
    L --> N[Transaction and Alert Views]
    L --> O[Investigation Demo]
```

The editable Mermaid source is available in `docs/architecture.mmd`.

## Machine Learning

Two supervised classification models were evaluated using the same stratified train-test split (`test_size=0.2`, `random_state=42`):

1. Logistic Regression with StandardScaler and balanced class weights.
2. Random Forest with 100 estimators, maximum depth 12, minimum leaf size 2, and balanced subsampling.

The model with the higher Average Precision score was selected.

### Model Comparison

| Metric | Logistic Regression | Random Forest |
|---|---:|---:|
| Average Precision | 71.90% | **84.67%** |
| ROC-AUC | 97.21% | **97.65%** |
| Precision | 6.10% | **84.21%** |
| Recall | **91.84%** | 81.63% |
| F1-score | 11.44% | **82.90%** |

Random Forest was selected based on its higher Average Precision.

The metrics above are from the saved model comparison results. Precision, recall and F1 use a classification threshold of 0.5. These are evaluation results on the project's test split, not guarantees of real-world performance.

Saved model artifacts and evaluation results are in `outputs/`:

- `fraud_model.joblib` — Logistic Regression baseline.
- `fraud_model_best.joblib` — selected Random Forest model.
- `model_comparison.json` — comparison metrics.
- `model_metrics.json` — Logistic Regression evaluation metrics.
- `label_distribution.png` — dataset label distribution visualisation.

## Project Structure

```text
CreditSentinel_MVP_Starter/
├── api.py
├── requirements.txt
├── README.md
├── .gitignore
├── database/
│   └── schema.sql
├── docs/
│   └── architecture.mmd
├── frontend/
│   └── index.html
├── ml/
│   ├── inspect_dataset.py
│   ├── train_model.py
│   └── compare_models.py
└── outputs/
    ├── fraud_model.joblib
    ├── fraud_model_best.joblib
    ├── label_distribution.png
    ├── model_comparison.json
    └── model_metrics.json
```

The dataset is intentionally not included in this repository. The application expects it at `data/transactions.csv`.

## Setup and Installation

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd CreditSentinel_MVP_Starter
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Add the dataset

Place your permitted credit-card transaction dataset at:

```text
data/transactions.csv
```

The current scripts expect a target column named `Class`, with 0 representing genuine transactions and 1 representing fraudulent transactions.

The dataset is not distributed with this repository. Obtain it separately and verify its source and usage permissions.

### 5. Inspect the dataset

```bash
python ml/inspect_dataset.py data/transactions.csv --target Class
```

This reports dataset dimensions, columns, missing values and label distribution, and saves a chart under `outputs/`.

### 6. Train or compare models (optional)

Train the Logistic Regression baseline:

```bash
python ml/train_model.py
```

Compare Logistic Regression and Random Forest:

```bash
python ml/compare_models.py
```

The comparison script saves the selected model to `outputs/fraud_model_best.joblib`.

## PostgreSQL Setup

The API connects locally using:

```python
psycopg.connect("dbname=creditsentinel")
```

Create the database:

```bash
createdb creditsentinel
```

Apply the schema:

```bash
psql -d creditsentinel -f database/schema.sql
```

The schema defines 13 relational tables covering users, accounts, merchants, devices, locations, transactions, transaction features, predictions, risk scores, alerts, investigations, investigation actions and audit logs.

### Create a demo account

The prediction API currently assumes `account_id = 1` exists. On a fresh database, create a demo user and account:

```sql
INSERT INTO app_users (full_name, email, password_hash)
VALUES ('Demo Investigator', 'demo@example.com', 'NOT_USED_BY_THIS_DEMO')
ON CONFLICT (email) DO NOTHING;

INSERT INTO accounts (user_id, account_ref, account_type)
SELECT user_id, 'CS-DEMO-ACCOUNT', 'DEMO'
FROM app_users
WHERE email = 'demo@example.com'
ON CONFLICT (account_ref) DO NOTHING;
```

Run this SQL using:

```bash
psql -d creditsentinel
```

If your database already contains records, verify that account ID 1 exists before using database-backed predictions.

The schema is a starter design and should be reviewed before production use.

## Running the Application

### 1. Start the FastAPI backend

From the project root:

```bash
uvicorn api:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

### 2. Start the frontend

In a separate terminal, from the project root:

```bash
python3 -m http.server 5500 --directory frontend
```

Open:

`http://127.0.0.1:5500`

The frontend currently uses a local API base URL. For a remote deployment, configure the API URL and CORS settings accordingly.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API welcome/status response |
| GET | `/health` | Health check |
| GET | `/sample-transactions` | Sample genuine and fraudulent dataset records |
| POST | `/predict` | Predict fraud probability and save the result to PostgreSQL |
| GET | `/db-transactions` | Retrieve stored transaction and prediction records |
| GET | `/analytics` | Return dataset transaction counts and fraud rate |

Interactive API documentation is available at `/docs` while the backend is running.

### Prediction and Risk Scoring

The `/predict` endpoint accepts a transaction feature dictionary matching the trained model's expected features.

The Random Forest model returns a fraud probability. The API converts it into a risk score:

`Risk Score = Fraud Probability × 100`

Risk levels are assigned as follows:

| Risk score | Risk level |
|---|---|
| Below 25 | Low |
| 25 to below 50 | Medium |
| 50 to below 75 | High |
| 75 to 100 | Critical |

An alert record is created when the risk score is at least 50.

The current implementation stores the anomaly and rule components as zero. A separate anomaly-detection pipeline and rule-based scoring system are not yet implemented.

## Current Limitations

- The dataset must be supplied separately.
- PostgreSQL must be configured locally for database-backed predictions.
- The API currently assumes a demo account with `account_id = 1`.
- The frontend contains illustrative sample records in some views.
- Investigation actions are currently demo interactions and are not fully persisted by the backend.
- The model-insights dashboard contains planned model information and should not be interpreted as a live model-monitoring interface.
- Authentication, production deployment, monitoring and production-grade security are outside the current prototype scope.

## Future Improvements

- Integrate anomaly detection, such as Isolation Forest.
- Add explainability using SHAP.
- Implement persistent investigation workflows and audit logging.
- Add authentication and role-based access control.
- Improve configurable risk scoring and alert management.
- Deploy the backend and database in a production-like environment.

---

**CreditSentinel** — An academic project exploring machine-learning-based fraud detection, risk scoring and transaction monitoring.
