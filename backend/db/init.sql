-- DPDP Privacy Sentinel - Database Initialization
-- This script runs on first container start

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- ENUM TYPES
-- ============================================================

CREATE TYPE rule_severity AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL');
CREATE TYPE rule_action AS ENUM ('ALERT', 'BLOCK', 'MASK', 'LOG_ONLY');
CREATE TYPE incident_status AS ENUM ('OPEN', 'INVESTIGATING', 'REMEDIATED', 'FALSE_POSITIVE', 'RESOLVED');

-- ============================================================
-- PURPOSE DECLARATIONS
-- ============================================================

CREATE TABLE purpose_declarations (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    description TEXT NOT NULL,
    allowed_pii_types TEXT[] NOT NULL DEFAULT '{}',
    allowed_fields TEXT[] NOT NULL DEFAULT '{}',
    legal_basis TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PRIVACY EVENTS (Partitioned by month for high write throughput)
-- ============================================================

CREATE TABLE privacy_events (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    source_id VARCHAR(64) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    purpose_id VARCHAR(64),
    payload JSONB NOT NULL,
    payload_text TEXT,
    pii_detected BOOLEAN DEFAULT FALSE,
    pii_entities JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);

-- BRIN index for time-series queries (low write overhead)
CREATE INDEX idx_events_timestamp_brin ON privacy_events USING BRIN (created_at);
CREATE INDEX idx_events_source ON privacy_events (source_id, created_at);
CREATE INDEX idx_events_pii_detected ON privacy_events (pii_detected) WHERE pii_detected = TRUE;

-- Create partitions for current and next months
CREATE TABLE privacy_events_y2026m08 PARTITION OF privacy_events
    FOR VALUES FROM ('2026-08-01 00:00:00+00') TO ('2026-09-01 00:00:00+00');
CREATE TABLE privacy_events_y2026m09 PARTITION OF privacy_events
    FOR VALUES FROM ('2026-09-01 00:00:00+00') TO ('2026-10-01 00:00:00+00');
CREATE TABLE privacy_events_y2026m10 PARTITION OF privacy_events
    FOR VALUES FROM ('2026-10-01 00:00:00+00') TO ('2026-11-01 00:00:00+00');
CREATE TABLE privacy_events_y2026m11 PARTITION OF privacy_events
    FOR VALUES FROM ('2026-11-01 00:00:00+00') TO ('2026-12-01 00:00:00+00');
CREATE TABLE privacy_events_y2026m12 PARTITION OF privacy_events
    FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');

-- Default partition catches any events outside defined ranges
CREATE TABLE privacy_events_default PARTITION OF privacy_events DEFAULT;

-- ============================================================
-- COMPLIANCE RULES
-- ============================================================

CREATE TABLE compliance_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_code VARCHAR(32) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    framework VARCHAR(32) NOT NULL DEFAULT 'DPDP_2023',
    target_entities TEXT[] NOT NULL DEFAULT '{}',
    severity rule_severity NOT NULL DEFAULT 'HIGH',
    action rule_action NOT NULL DEFAULT 'ALERT',
    conditions JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- COMPLIANCE INCIDENTS (Violations)
-- ============================================================

CREATE TABLE compliance_incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id UUID REFERENCES compliance_rules(id) ON DELETE SET NULL,
    event_id UUID NOT NULL,
    source_id VARCHAR(64) NOT NULL,
    pillar VARCHAR(32) NOT NULL DEFAULT 'PII_LEAKAGE',
    severity rule_severity NOT NULL DEFAULT 'HIGH',
    status incident_status NOT NULL DEFAULT 'OPEN',
    violation_summary TEXT NOT NULL,
    pii_types_detected TEXT[] NOT NULL DEFAULT '{}',
    redacted_snippet TEXT,
    remediation_advice JSONB,
    assigned_to VARCHAR(128),
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_incidents_status_severity ON compliance_incidents (status, severity, created_at DESC);
CREATE INDEX idx_incidents_pillar ON compliance_incidents (pillar, created_at DESC);
CREATE INDEX idx_incidents_source ON compliance_incidents (source_id, created_at DESC);

-- ============================================================
-- INCIDENT AUDIT LOG (immutable compliance proof)
-- ============================================================

CREATE TABLE incident_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID NOT NULL REFERENCES compliance_incidents(id) ON DELETE CASCADE,
    actor_id VARCHAR(128) NOT NULL DEFAULT 'system',
    action_taken VARCHAR(64) NOT NULL,
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_incident ON incident_audit_logs (incident_id, created_at);

-- ============================================================
-- RETENTION POLICIES
-- ============================================================

CREATE TABLE retention_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    data_category VARCHAR(64) NOT NULL,
    purpose_id VARCHAR(64) REFERENCES purpose_declarations(id),
    retention_days INTEGER NOT NULL,
    legal_basis TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- SEED DATA: Default compliance rules
-- ============================================================

INSERT INTO compliance_rules (rule_code, title, description, framework, target_entities, severity, action, conditions) VALUES
    ('DPDP-PII-AADHAAR', 'Unmasked Aadhaar Number Detected', 'Raw Aadhaar number found in event payload without masking. Violation of UIDAI masking guidelines and DPDP Section 8(5).', 'DPDP_2023', ARRAY['IN_AADHAAR'], 'CRITICAL', 'ALERT', '{"check": "pii_presence", "entity": "IN_AADHAAR"}'::jsonb),
    ('DPDP-PII-PAN', 'Unmasked PAN Number Detected', 'Raw PAN card number found in event payload. Violation of DPDP Section 8(5).', 'DPDP_2023', ARRAY['IN_PAN'], 'HIGH', 'ALERT', '{"check": "pii_presence", "entity": "IN_PAN"}'::jsonb),
    ('DPDP-PII-PHONE', 'Unmasked Phone Number Detected', 'Raw phone number found in event payload.', 'DPDP_2023', ARRAY['IN_PHONE_NUMBER'], 'MEDIUM', 'ALERT', '{"check": "pii_presence", "entity": "IN_PHONE_NUMBER"}'::jsonb),
    ('DPDP-PII-EMAIL', 'Unmasked Email Address Detected', 'Raw email address found in event payload.', 'DPDP_2023', ARRAY['EMAIL_ADDRESS'], 'MEDIUM', 'ALERT', '{"check": "pii_presence", "entity": "EMAIL_ADDRESS"}'::jsonb),
    ('DPDP-PII-IFSC', 'Bank IFSC Code Detected', 'IFSC code found in event payload, may indicate financial data exposure.', 'DPDP_2023', ARRAY['IN_IFSC'], 'MEDIUM', 'ALERT', '{"check": "pii_presence", "entity": "IN_IFSC"}'::jsonb),
    ('DPDP-PII-BANK', 'Bank Account Number Detected', 'Raw bank account number found in event payload.', 'DPDP_2023', ARRAY['IN_BANK_ACCOUNT'], 'HIGH', 'ALERT', '{"check": "pii_presence", "entity": "IN_BANK_ACCOUNT"}'::jsonb),
    ('DPDP-PII-PASSPORT', 'Passport Number Detected', 'Raw passport number found in event payload.', 'DPDP_2023', ARRAY['IN_PASSPORT'], 'HIGH', 'ALERT', '{"check": "pii_presence", "entity": "IN_PASSPORT"}'::jsonb),
    ('DPDP-PURPOSE-EXCESS', 'Excess Data Collection', 'Data collected beyond declared purpose. Violation of DPDP Section 6(1) - consent limited to necessary data.', 'DPDP_2023', ARRAY[]::TEXT[], 'HIGH', 'ALERT', '{"check": "purpose_violation"}'::jsonb),
    ('DPDP-RETENTION-OVERDUE', 'Data Retained Beyond Policy', 'Personal data retained beyond configured retention period. Violation of DPDP Section 8(7).', 'DPDP_2023', ARRAY[]::TEXT[], 'HIGH', 'ALERT', '{"check": "retention_violation"}'::jsonb),
    ('DPDP-ERASURE-INCOMPLETE', 'Incomplete Erasure', 'Erasure request not fulfilled across all storage layers. Violation of DPDP Section 12(3).', 'DPDP_2023', ARRAY[]::TEXT[], 'CRITICAL', 'ALERT', '{"check": "erasure_violation"}'::jsonb);

-- ============================================================
-- SEED DATA: Default purpose declarations
-- ============================================================

INSERT INTO purpose_declarations (id, name, description, allowed_pii_types, allowed_fields, legal_basis) VALUES
    ('otp_authentication', 'OTP Authentication', 'OTP-based user verification for login and signup', ARRAY['IN_PHONE_NUMBER'], ARRAY['phone_number'], 'Consent - Section 6(1)'),
    ('payment_processing', 'Payment Processing', 'Processing user payments and transactions', ARRAY['PERSON', 'IN_PAN', 'IN_BANK_ACCOUNT'], ARRAY['name', 'card_number', 'billing_address', 'pan'], 'Consent - Section 6(1)'),
    ('kyc_verification', 'KYC Verification', 'Know Your Customer identity verification', ARRAY['IN_AADHAAR', 'IN_PAN', 'PERSON', 'IN_PHONE_NUMBER', 'EMAIL_ADDRESS'], ARRAY['name', 'aadhaar', 'pan', 'phone', 'email', 'address'], 'Legal obligation - Section 7(b)'),
    ('customer_support', 'Customer Support', 'Handling customer queries and complaints', ARRAY['PERSON', 'IN_PHONE_NUMBER', 'EMAIL_ADDRESS'], ARRAY['name', 'phone', 'email', 'ticket_id'], 'Consent - Section 6(1)');

-- ============================================================
-- SEED DATA: Default retention policies
-- ============================================================

INSERT INTO retention_policies (data_category, purpose_id, retention_days, legal_basis) VALUES
    ('user_profile', 'otp_authentication', 365, 'Business requirement - 1 year'),
    ('payment_records', 'payment_processing', 2555, 'Income Tax Act - 7 years'),
    ('kyc_documents', 'kyc_verification', 1825, 'RBI KYC Guidelines - 5 years'),
    ('support_tickets', 'customer_support', 180, 'Business requirement - 6 months'),
    ('session_logs', 'otp_authentication', 30, 'Minimal retention - 30 days'),
    ('error_logs', NULL, 90, 'Operational requirement - 90 days');
