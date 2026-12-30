CREATE TABLE IF NOT EXISTS plans (
    plan_id    uuid PRIMARY KEY,
    site_id    text NOT NULL,
    start_at   timestamptz NOT NULL,
    body       jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (site_id, start_at)
);
