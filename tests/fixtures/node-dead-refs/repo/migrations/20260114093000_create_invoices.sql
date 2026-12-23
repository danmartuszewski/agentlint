CREATE TABLE invoices (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  number text NOT NULL,
  status text NOT NULL DEFAULT 'queued',
  UNIQUE (tenant_id, number)
);

ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_only ON invoices
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
