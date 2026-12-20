ALTER TABLE fundamental.source_acquisition_audits
    ADD COLUMN IF NOT EXISTS diagnostics JSONB NOT NULL DEFAULT '{}'::jsonb;

INSERT INTO fundamental.schema_migrations(version)
VALUES ('fundamental-metadata-v3')
ON CONFLICT (version) DO NOTHING;
