/*
  # Billing, Invoicing & Accounting

  1. New Tables
    - `invoices` - Customer invoices for all services
    - `invoice_lines` - Line items on invoices
    - `payments_ar` - Accounts receivable payments
    - `tax_codes` - Tax configuration (GST, VAT)
    - `audit_logs` - Complete audit trail
    
  2. Features
    - Multi-entity invoicing (residents, partners, guests)
    - Flexible tax handling
    - Payment tracking and reconciliation
    - Complete audit trail
    
  3. Security
    - Enable RLS with org-level isolation
*/

-- Tax Configuration
CREATE TABLE IF NOT EXISTS tax_codes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  code varchar(32) NOT NULL, -- GST_12, GST_18, CGST_SGST
  rate numeric(5,2) NOT NULL,
  jurisdiction varchar(64) DEFAULT 'IN',
  accounts jsonb -- mapping to GL
);

-- Invoices
CREATE TABLE IF NOT EXISTS invoices (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  customer_kind varchar(16) NOT NULL, -- resident|partner|guest
  customer_id uuid NOT NULL,
  invoice_no varchar(64) NOT NULL,
  date date NOT NULL,
  due_date date,
  status varchar(16) DEFAULT 'draft', -- draft|issued|paid|partial|void
  currency varchar(8) DEFAULT 'INR',
  totals jsonb, -- {sub:..., tax:..., grand:...}
  metadata jsonb,
  UNIQUE(org_id, invoice_no)
);

-- Invoice Line Items
CREATE TABLE IF NOT EXISTS invoice_lines (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  invoice_id uuid REFERENCES invoices(id) ON DELETE CASCADE,
  code varchar(32), -- RENT|CAM|ENERGY|SERVICE|ROOM
  description text,
  qty numeric(14,3) DEFAULT 1,
  price numeric(14,2) NOT NULL,
  tax_pct numeric(5,2) DEFAULT 0
);

-- Payments (Accounts Receivable)
CREATE TABLE IF NOT EXISTS payments_ar (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  invoice_id uuid REFERENCES invoices(id),
  method varchar(24), -- upi|card|bank|cash|cheque|gateway
  ref_no varchar(64),
  amount numeric(14,2) NOT NULL,
  paid_at timestamptz DEFAULT now(),
  metadata jsonb
);

-- Audit Logs
CREATE TABLE IF NOT EXISTS audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  actor_user_id uuid,
  resource varchar(64),
  resource_id uuid,
  action varchar(32), -- create|update|delete|approve|login
  before jsonb,
  after jsonb,
  ts timestamptz DEFAULT now(),
  ip inet,
  ua text
);

-- Enable RLS
ALTER TABLE tax_codes ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoice_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments_ar ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "tax_codes_isolation" ON tax_codes
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "invoices_isolation" ON invoices
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "invoice_lines_isolation" ON invoice_lines
  USING (
    EXISTS (
      SELECT 1 FROM invoices WHERE id = invoice_lines.invoice_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

CREATE POLICY "payments_ar_isolation" ON payments_ar
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "audit_logs_isolation" ON audit_logs
  USING (org_id = current_setting('app.org_id', true)::uuid);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_invoices_org_site ON invoices(org_id, site_id);
CREATE INDEX IF NOT EXISTS idx_invoices_customer ON invoices(customer_kind, customer_id);
CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_payments_ar_invoice ON payments_ar(invoice_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_org_resource ON audit_logs(org_id, resource);