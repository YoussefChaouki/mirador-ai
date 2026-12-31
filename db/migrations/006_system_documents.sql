-- Documents that describe the system under analysis, cut into passages.
-- Kept apart from threat_patterns: these say what the system does, not which
-- attacks exist. Only the Reader agent searches them, one document at a time.
CREATE TABLE IF NOT EXISTS system_documents (
    id         TEXT        PRIMARY KEY,
    filename   TEXT        NOT NULL,
    page_count INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS system_document_passages (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id TEXT    NOT NULL REFERENCES system_documents (id) ON DELETE CASCADE,
    page        INTEGER,
    section     TEXT,
    content     TEXT    NOT NULL,
    -- Reads like an order to an AI: shown to the user, never to the model.
    withheld    BOOLEAN NOT NULL DEFAULT FALSE,
    embedding   VECTOR(1536),
    -- 'simple' does no stemming, so it works in any language.
    search      TSVECTOR GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED
);

-- A search reads the few hundred passages of one document, so an exact scan
-- behind this index is enough (see 004_exact_vector_search.sql).
CREATE INDEX IF NOT EXISTS system_document_passages_document_idx
    ON system_document_passages (document_id);
