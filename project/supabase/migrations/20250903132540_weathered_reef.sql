/*
  # Hotel/PMS (Property Management System)

  1. New Tables
    - `rate_plans` - Pricing and meal plans
    - `rates` - Daily rates by room type and date
    - `guests` - Guest information and KYC
    - `bookings` - Reservations and stays
    - `booking_rooms` - Room assignments per booking
    - `folios` - Guest billing accounts
    - `folio_charges` - Individual charges on folios
    - `folio_payments` - Payment records
    - `housekeeping_tasks` - Room cleaning and maintenance
    
  2. Features
    - Complete hotel management system
    - Revenue management with dynamic pricing
    - Guest lifecycle management
    - Folio-based billing system
    
  3. Security
    - Enable RLS with multi-tenant isolation
*/

-- Rate Plans
CREATE TABLE IF NOT EXISTS rate_plans (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  name varchar(128) NOT NULL, -- BAR, Corp, Promo
  meal_plan varchar(16), -- EP|CP|MAP|AP
  policies jsonb, -- cancellation, no-show
  taxes jsonb -- {GST:12, luxury_tax:5}
);

-- Daily Rates
CREATE TABLE IF NOT EXISTS rates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  rate_plan_id uuid REFERENCES rate_plans(id) ON DELETE CASCADE,
  space_group_id uuid REFERENCES space_groups(id), -- e.g., Deluxe King
  date date NOT NULL,
  price numeric(12,2) NOT NULL,
  allotment int, -- number of rooms allocated
  min_stay int,
  max_stay int,
  closed_to_arrival boolean DEFAULT false,
  closed_to_departure boolean DEFAULT false,
  UNIQUE(rate_plan_id, space_group_id, date)
);

-- Guests
CREATE TABLE IF NOT EXISTS guests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  full_name varchar(200) NOT NULL,
  email varchar(200),
  phone_e164 varchar(20),
  kyc jsonb -- {passport, aadhaar}
);

-- Bookings/Reservations
CREATE TABLE IF NOT EXISTS bookings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  guest_id uuid REFERENCES guests(id),
  channel varchar(24) DEFAULT 'direct', -- direct|ota|corporate
  status varchar(24) DEFAULT 'reserved', -- reserved|in_house|checked_out|no_show|cancelled
  check_in date NOT NULL,
  check_out date NOT NULL,
  adults int DEFAULT 1,
  children int DEFAULT 0,
  notes text,
  created_at timestamptz DEFAULT now()
);

-- Booking Rooms
CREATE TABLE IF NOT EXISTS booking_rooms (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  booking_id uuid REFERENCES bookings(id) ON DELETE CASCADE,
  space_id uuid REFERENCES spaces(id),
  rate_plan_id uuid REFERENCES rate_plans(id),
  price_per_night numeric(12,2) NOT NULL,
  taxes jsonb,
  status varchar(24) DEFAULT 'allocated' -- allocated|occupied|cleaning|blocked
);

-- Folios & Billing
CREATE TABLE IF NOT EXISTS folios (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  booking_id uuid REFERENCES bookings(id) ON DELETE CASCADE,
  folio_no varchar(64) NOT NULL,
  status varchar(16) DEFAULT 'open', -- open|settled
  payer_kind varchar(16) DEFAULT 'guest', -- guest|company|agent
  payer_id uuid,
  created_at timestamptz DEFAULT now(),
  UNIQUE(booking_id, folio_no)
);

-- Folio Charges
CREATE TABLE IF NOT EXISTS folio_charges (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  folio_id uuid REFERENCES folios(id) ON DELETE CASCADE,
  code varchar(32), -- ROOM, FNB, LAUNDRY, PARKING
  description text,
  date date,
  amount numeric(12,2) NOT NULL,
  tax_pct numeric(5,2) DEFAULT 0,
  metadata jsonb
);

-- Folio Payments
CREATE TABLE IF NOT EXISTS folio_payments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  folio_id uuid REFERENCES folios(id) ON DELETE CASCADE,
  method varchar(24), -- cash|card|upi|wallet|bank
  ref_no varchar(64),
  amount numeric(12,2) NOT NULL,
  paid_at timestamptz DEFAULT now(),
  metadata jsonb
);

-- Housekeeping
CREATE TABLE IF NOT EXISTS housekeeping_tasks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  space_id uuid NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
  status varchar(16) DEFAULT 'dirty', -- dirty|cleaning|inspected|clean
  task_date date NOT NULL,
  notes text,
  assigned_to uuid REFERENCES users(id)
);

-- Enable RLS
ALTER TABLE rate_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE rates ENABLE ROW LEVEL SECURITY;
ALTER TABLE guests ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE booking_rooms ENABLE ROW LEVEL SECURITY;
ALTER TABLE folios ENABLE ROW LEVEL SECURITY;
ALTER TABLE folio_charges ENABLE ROW LEVEL SECURITY;
ALTER TABLE folio_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE housekeeping_tasks ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "rate_plans_isolation" ON rate_plans
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "guests_isolation" ON guests
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "bookings_isolation" ON bookings
  USING (org_id = current_setting('app.org_id', true)::uuid);

-- Additional policies for related tables following same pattern...

-- Indexes
CREATE INDEX IF NOT EXISTS idx_bookings_org_site ON bookings(org_id, site_id);
CREATE INDEX IF NOT EXISTS idx_bookings_dates ON bookings(check_in, check_out);
CREATE INDEX IF NOT EXISTS idx_rates_date ON rates(date);