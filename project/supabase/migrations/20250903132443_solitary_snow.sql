/*
  # Users and Authentication

  1. New Tables
    - `users` - System users within organizations
    - `roles` - Role definitions for RBAC
    - `user_roles` - User-role assignments
    - `role_policies` - ABAC policies per role
    - `user_oauth_google` - Google OAuth linkages
    - `user_otp` - Mobile OTP management
    
  2. Security
    - Enable RLS on all tables
    - Multi-tenant isolation via org_id
    - Support for Google OAuth and SMS OTP authentication
*/

-- Users
CREATE TABLE IF NOT EXISTS users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  full_name varchar(200) NOT NULL,
  email varchar(200),
  phone_e164 varchar(20),
  picture_url text,
  status varchar(16) DEFAULT 'active',
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  UNIQUE(org_id, email),
  UNIQUE(org_id, phone_e164)
);

-- Roles
CREATE TABLE IF NOT EXISTS roles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  name varchar(64) NOT NULL, -- admin, manager, accountant, fm, frontdesk, hk, guard
  description text,
  UNIQUE(org_id, name)
);

-- User-Role assignments
CREATE TABLE IF NOT EXISTS user_roles (
  user_id uuid REFERENCES users(id) ON DELETE CASCADE,
  role_id uuid REFERENCES roles(id) ON DELETE CASCADE,
  PRIMARY KEY(user_id, role_id)
);

-- ABAC policy rules per role
CREATE TABLE IF NOT EXISTS role_policies (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  resource varchar(64) NOT NULL, -- e.g. asset, work_order, booking
  action varchar(32) NOT NULL, -- read|write|approve|delete|export
  condition jsonb -- e.g. {"site_id": "*", "own": true}
);

-- Google OAuth linkages
CREATE TABLE IF NOT EXISTS user_oauth_google (
  user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  google_sub varchar(128) NOT NULL UNIQUE, -- subject id from Google
  email varchar(200) NOT NULL,
  last_login_at timestamptz
);

-- Mobile OTP (via SMS provider)
CREATE TABLE IF NOT EXISTS user_otp (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  phone_e164 varchar(20) NOT NULL,
  otp_hash text NOT NULL,
  expires_at timestamptz NOT NULL,
  attempts int DEFAULT 0,
  consumed_at timestamptz
);

-- Enable RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE role_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_oauth_google ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_otp ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "users_isolation" ON users
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "roles_isolation" ON roles
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "user_roles_isolation" ON user_roles
  USING (
    EXISTS (
      SELECT 1 FROM users WHERE id = user_roles.user_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

CREATE POLICY "role_policies_isolation" ON role_policies
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "user_oauth_google_isolation" ON user_oauth_google
  USING (
    EXISTS (
      SELECT 1 FROM users WHERE id = user_oauth_google.user_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

CREATE POLICY "user_otp_isolation" ON user_otp
  USING (org_id = current_setting('app.org_id', true)::uuid);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_users_org_id ON users(org_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(org_id, email);
CREATE INDEX IF NOT EXISTS idx_users_phone ON users(org_id, phone_e164);
CREATE INDEX IF NOT EXISTS idx_user_oauth_google_sub ON user_oauth_google(google_sub);
CREATE INDEX IF NOT EXISTS idx_user_otp_phone ON user_otp(org_id, phone_e164);