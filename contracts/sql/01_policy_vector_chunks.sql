-- PostgreSQL + pgvector schema for versioned enterprise banking policy chunks.
-- Enforces effective-date supersession filtering BEFORE vector distance ranking
-- so superseded policies cannot leak into top-k retrieval results.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS banking_policy_chunks (
    chunk_id          TEXT PRIMARY KEY,
    policy_family     TEXT NOT NULL,
    policy_version    INTEGER NOT NULL CHECK (policy_version >= 1),
    status            TEXT NOT NULL CHECK (status IN ('ACTIVE', 'SUPERSEDED', 'DRAFT')),
    effective_from    DATE NOT NULL,
    effective_to      DATE,
    superseded_by     TEXT REFERENCES banking_policy_chunks(chunk_id),
    jurisdiction      TEXT NOT NULL DEFAULT 'US-FEDERAL',
    numeric_threshold NUMERIC(14, 2),
    polarity_clause   TEXT NOT NULL CHECK (polarity_clause IN ('AFFIRMATIVE', 'NEGATED', 'RANGE')),
    chunk_text        TEXT NOT NULL,
    embedding         vector(1024) NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_effective_window CHECK (
        effective_to IS NULL OR effective_to >= effective_from
    )
);

CREATE INDEX IF NOT EXISTS idx_policy_chunks_active_family
    ON banking_policy_chunks (policy_family, effective_from DESC)
    WHERE status = 'ACTIVE';

-- Active-only view: prevents superseded chunks from entering candidate retrieval.
CREATE OR REPLACE VIEW v_active_banking_policy_chunks AS
SELECT
    chunk_id,
    policy_family,
    policy_version,
    effective_from,
    jurisdiction,
    numeric_threshold,
    polarity_clause,
    chunk_text,
    embedding
FROM banking_policy_chunks
WHERE status = 'ACTIVE'
  AND effective_to IS NULL;

-- Audit query: detect chunks that share a policy family with an active version
-- but remain indexed in a legacy vector store without a supersession pointer.
SELECT
    old_c.chunk_id AS stale_chunk_id,
    old_c.policy_family,
    old_c.policy_version AS stale_version,
    act_c.chunk_id AS active_chunk_id,
    act_c.policy_version AS active_version
FROM banking_policy_chunks old_c
JOIN banking_policy_chunks act_c
  ON old_c.policy_family = act_c.policy_family
 AND act_c.status = 'ACTIVE'
WHERE old_c.status = 'SUPERSEDED'
  AND old_c.superseded_by IS NULL
ORDER BY old_c.policy_family, old_c.policy_version;
