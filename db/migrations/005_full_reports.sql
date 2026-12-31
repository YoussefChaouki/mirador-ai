-- Full reports: every surface with its evidence and mitigations.
-- Kept apart from threat_report_summaries, which stays small and is the only
-- table the Planner searches.
CREATE TABLE IF NOT EXISTS threat_reports (
    id         TEXT        PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    report     JSONB       NOT NULL
);
