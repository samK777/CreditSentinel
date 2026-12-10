-- CreditSentinel starter schema for PostgreSQL
-- Draft schema: review/adjust before production use.
CREATE TABLE IF NOT EXISTS app_users (
    user_id BIGSERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'INVESTIGATOR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES app_users(user_id),
    account_ref VARCHAR(80) UNIQUE NOT NULL,
    account_type VARCHAR(40),
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS merchants (
    merchant_id BIGSERIAL PRIMARY KEY,
    merchant_name VARCHAR(160) NOT NULL,
    merchant_category VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS devices (
    device_id BIGSERIAL PRIMARY KEY,
    device_fingerprint VARCHAR(255) UNIQUE NOT NULL,
    device_type VARCHAR(80),
    first_seen_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS locations (
    location_id BIGSERIAL PRIMARY KEY,
    country_code VARCHAR(3),
    region VARCHAR(120),
    city VARCHAR(120),
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id BIGSERIAL PRIMARY KEY,
    external_txn_ref VARCHAR(100) UNIQUE NOT NULL,
    account_id BIGINT NOT NULL REFERENCES accounts(account_id),
    merchant_id BIGINT REFERENCES merchants(merchant_id),
    device_id BIGINT REFERENCES devices(device_id),
    location_id BIGINT REFERENCES locations(location_id),
    amount NUMERIC(14,2) NOT NULL CHECK (amount >= 0),
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    transaction_time TIMESTAMPTZ NOT NULL,
    channel VARCHAR(40),
    source_label VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transaction_features (
    feature_id BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL UNIQUE REFERENCES transactions(transaction_id),
    feature_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_predictions (
    prediction_id BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(transaction_id),
    model_name VARCHAR(100) NOT NULL,
    model_version VARCHAR(80),
    fraud_probability NUMERIC(7,6) CHECK (fraud_probability BETWEEN 0 AND 1),
    predicted_label BOOLEAN,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS risk_scores (
    risk_score_id BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(transaction_id),
    prediction_id BIGINT REFERENCES model_predictions(prediction_id),
    fraud_component NUMERIC(6,3),
    anomaly_component NUMERIC(6,3),
    rule_component NUMERIC(6,3),
    risk_score NUMERIC(5,2) NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('Low','Medium','High','Critical')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fraud_alerts (
    alert_id BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(transaction_id),
    risk_score_id BIGINT NOT NULL REFERENCES risk_scores(risk_score_id),
    severity VARCHAR(20) NOT NULL,
    alert_status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(transaction_id, risk_score_id)
);

CREATE TABLE IF NOT EXISTS investigations (
    investigation_id BIGSERIAL PRIMARY KEY,
    alert_id BIGINT NOT NULL REFERENCES fraud_alerts(alert_id),
    assigned_to BIGINT REFERENCES app_users(user_id),
    investigation_status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    conclusion VARCHAR(30),
    notes TEXT,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS investigation_actions (
    action_id BIGSERIAL PRIMARY KEY,
    investigation_id BIGINT NOT NULL REFERENCES investigations(investigation_id),
    actor_user_id BIGINT REFERENCES app_users(user_id),
    action_type VARCHAR(80) NOT NULL,
    action_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id BIGSERIAL PRIMARY KEY,
    actor_user_id BIGINT REFERENCES app_users(user_id),
    entity_type VARCHAR(80) NOT NULL,
    entity_id BIGINT,
    action VARCHAR(100) NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transactions_time ON transactions(transaction_time DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_risk_scores_level ON risk_scores(risk_level);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON fraud_alerts(alert_status);
