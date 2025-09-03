/*
  # Space Model (Rooms/Units/Shops/Areas)

  1. New Tables
    - `spaces` - Unified space abstraction for rooms, units, shops, areas
    - `space_groups` - Grouping for room types, shop categories
    - `space_group_members` - Many-to-many relationship
    
  2. Features
    - Support for hotel rooms, apartments, shops, offices, parking
    - Flexible attributes via JSONB
    - Hierarchical grouping system
    
  3. Security
    - Enable RLS with org_id isolation
*/

-- Create enum for space kinds
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'space_kind') THEN
    CREATE TYPE space_kind AS ENUM ('room','apartment','shop','office','warehouse','meeting_room','hall','common_area','parking');
  END IF;
END $$;

-- Spaces
CREATE TABLE IF NOT EXISTS spaces (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  code varchar(64) NOT NULL, -- 101, A-1203, SH-12
  name varchar(128),
  kind space_kind NOT NULL,
  floor varchar(32),
  building_block varchar(64),
  area_sqft numeric(12,2),
  beds int, 
  baths int,
  attributes jsonb, -- {view:"sea", smoking:false, furn:"semi", star_rating:5}
  status varchar(24) DEFAULT 'available', -- available|occupied|out_of_service
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now(),
  UNIQUE(org_id, site_id, code)
);

-- Space Groups (room types, shop categories)
CREATE TABLE IF NOT EXISTS space_groups (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL REFERENCES orgs(id) ON DELETE CASCADE,
  site_id uuid NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
  name varchar(128) NOT NULL, -- Deluxe King, Food Court Shop, 2BHK
  kind space_kind NOT NULL,
  specs jsonb -- {base_rate, occupancy, amenities:[...]}
);

-- Space Group Members
CREATE TABLE IF NOT EXISTS space_group_members (
  group_id uuid REFERENCES space_groups(id) ON DELETE CASCADE,
  space_id uuid REFERENCES spaces(id) ON DELETE CASCADE,
  PRIMARY KEY(group_id, space_id)
);

-- Enable RLS
ALTER TABLE spaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE space_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE space_group_members ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "spaces_isolation" ON spaces
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "space_groups_isolation" ON space_groups
  USING (org_id = current_setting('app.org_id', true)::uuid);

CREATE POLICY "space_group_members_isolation" ON space_group_members
  USING (
    EXISTS (
      SELECT 1 FROM space_groups WHERE id = space_group_members.group_id 
      AND org_id = current_setting('app.org_id', true)::uuid
    )
  );

-- Indexes
CREATE INDEX IF NOT EXISTS idx_spaces_org_site ON spaces(org_id, site_id);
CREATE INDEX IF NOT EXISTS idx_spaces_kind ON spaces(kind);
CREATE INDEX IF NOT EXISTS idx_spaces_status ON spaces(status);
CREATE INDEX IF NOT EXISTS idx_space_groups_org_site ON space_groups(org_id, site_id);