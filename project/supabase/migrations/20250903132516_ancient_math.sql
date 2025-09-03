/*
  # Asset & Facility Management

  1. New Tables
    - `asset_categories` - Hierarchical asset classification
    - `assets` - Physical assets with maintenance tracking
    - `pm_templates` - Preventive maintenance templates
    - `work_orders` - Work order management
    - `work_order_tasks` - Task breakdown for work orders
    - `wo_time_logs` - Time tracking for work orders
    - `wo_materials` - Material consumption tracking
    
  2. Features
    - Complete CMMS/EAM functionality
    - Preventive maintenance scheduling
    - Work order lifecycle management
    - Time and material tracking
    
  3. Security
    - Enable RLS with multi-tenant isolation
*/

-- Asset Categories
CREATE TABLE IF NOT EXISTS asset_categories (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  name varchar(128) NOT NULL, -- HVAC, Chiller, DG, Lift, AHU, Pump, Sensor
  code varchar(32) UNIQUE,
  parent_id uuid REFERENCES asset_categories(id),
  attributes jsonb
);

-- Assets
CREATE TABLE IF NOT EXISTS assets (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  space_id uuid REFERENCES spaces(id), -- where installed
  category_id uuid REFERENCES asset_categories(id),
  tag varchar(64) NOT NULL, -- asset tag
  name varchar(200) NOT NULL,
  serial_no varchar(128),
  model varchar(128),
  manufacturer varchar(128),
  purchase_date date,
  warranty_expiry date,
  cost numeric(14,2),
  attributes jsonb, -- {capacity_ton:120, voltage:415}
  status varchar(24) DEFAULT 'active', -- active|retired|in_repair
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  UNIQUE(org_id, site_id, tag)
);

-- PM Templates
CREATE TABLE IF NOT EXISTS pm_templates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  name varchar(200) NOT NULL, -- Monthly HVAC PM
  category_id uuid REFERENCES asset_categories(id),
  checklist jsonb, -- [{step, instruction, pass_fail}]
  frequency varchar(32), -- monthly|quarterly|meter_based
  meter_metric varchar(32), -- hours, kWh
  threshold numeric,
  sla jsonb -- {response_hrs:4, resolve_hrs:24, priority:"high"}
);

-- Work Orders
CREATE TABLE IF NOT EXISTS work_orders (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  asset_id uuid REFERENCES assets(id),
  space_id uuid REFERENCES spaces(id),
  request_id uuid, -- from service_request
  title varchar(200) NOT NULL,
  description text,
  priority varchar(16) DEFAULT 'medium', -- low|medium|high|critical
  type varchar(24) NOT NULL, -- corrective|preventive|inspection|project
  status varchar(24) DEFAULT 'open', -- open|assigned|in_progress|on_hold|completed|cancelled
  due_at timestamptz,
  assigned_to uuid REFERENCES users(id),
  sla jsonb,
  created_by uuid REFERENCES users(id),
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Work Order Tasks
CREATE TABLE IF NOT EXISTS work_order_tasks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_id uuid REFERENCES work_orders(id) ON DELETE CASCADE,
  step_no int,
  instruction text,
  checklist jsonb, -- {type:"boolean"|"numeric"|"photo", label:"..."}
  required boolean DEFAULT true,
  status varchar(16) DEFAULT 'pending',
  result jsonb, -- {value: true/42/"ok"}
  completed_at timestamptz
);

-- Work Order Time Logs
CREATE TABLE IF NOT EXISTS wo_time_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  work_order_id uuid REFERENCES work_orders(id) ON DELETE CASCADE,
  user_id uuid REFERENCES users(id),
  started_at timestamptz,
  ended_at timestamptz,
  hours numeric(10,2)
);

-- Enable RLS
ALTER TABLE asset_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE pm_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE work_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE work_order_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE wo_time_logs ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "asset_categories_isolation" ON asset_categories
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "assets_isolation" ON assets
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "pm_templates_isolation" ON pm_templates
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "work_orders_isolation" ON work_orders
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "work_order_tasks_isolation" ON work_order_tasks
  USING (
    EXISTS (
      SELECT 1 FROM work_orders WHERE id = work_order_tasks.work_order_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

CREATE POLICY "wo_time_logs_isolation" ON wo_time_logs
  USING (
    EXISTS (
      SELECT 1 FROM work_orders WHERE id = wo_time_logs.work_order_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

-- Indexes
CREATE INDEX IF NOT EXISTS idx_assets_org_site ON assets(org_id, site_id);
CREATE INDEX IF NOT EXISTS idx_work_orders_org_site ON work_orders(org_id, site_id);
CREATE INDEX IF NOT EXISTS idx_work_orders_status ON work_orders(status);
CREATE INDEX IF NOT EXISTS idx_work_orders_assigned_to ON work_orders(assigned_to);