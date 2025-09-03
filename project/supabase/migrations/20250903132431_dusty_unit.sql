/*
  # Organizations and Sites

  1. New Tables
    - `orgs` - SaaS customer organizations with billing and configuration
    - `sites` - Physical locations (hotels, malls, offices) under organizations
    
  2. Features
    - Multi-tenant organization structure
    - Site management with location data and categorization
    - Support for different property types (hotel, mall, residential, etc.)
    
  3. Security
    - Enable RLS on both tables
    - Organizations are isolated by default
*/

-- Organizations (SaaS customers)
CREATE TABLE IF NOT EXISTS orgs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name varchar(200) NOT NULL,
  legal_name varchar(200),
  gst_vat_id varchar(64),
  billing_email varchar(200),
  contact_phone varchar(32),
  plan varchar(32) NOT NULL DEFAULT 'pro', -- free|pro|enterprise
  locale varchar(16) DEFAULT 'en-IN',
  timezone varchar(64) DEFAULT 'Asia/Kolkata',
  status varchar(16) DEFAULT 'active',
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Sites (locations under organizations)
CREATE TABLE IF NOT EXISTS sites (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  name varchar(200) NOT NULL,
  code varchar(32), -- e.g., HOTEL_MUM_BKC, MALL_BLR_ORION
  kind varchar(24) NOT NULL, -- residential|commercial|hotel|mall|mixed|campus
  address jsonb, -- {line1, line2, city, state, country, pincode}
  geo jsonb, -- {lat, lng}
  opened_on date,
  status varchar(16) DEFAULT 'active',
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Enable RLS
ALTER TABLE orgs ENABLE ROW LEVEL SECURITY;
ALTER TABLE sites ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "orgs_isolation" ON orgs
  USING (id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "sites_isolation" ON sites
  USING (org_id = current_setting('app.org_id', true)::uuid);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_sites_org_id ON sites(org_id);
CREATE INDEX IF NOT EXISTS idx_sites_kind ON sites(kind);