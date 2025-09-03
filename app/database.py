from sqlalchemy import create_engine, Column, String, DateTime, Boolean, Integer, Numeric, Text, Date, JSON, ForeignKey, UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./property_management.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Database Models
class Organization(Base):
    __tablename__ = "orgs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    legal_name = Column(String(200))
    gst_vat_id = Column(String(64))
    billing_email = Column(String(200))
    contact_phone = Column(String(32))
    plan = Column(String(32), default="pro")
    locale = Column(String(16), default="en-IN")
    timezone = Column(String(64), default="Asia/Kolkata")
    status = Column(String(16), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Site(Base):
    __tablename__ = "sites"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    code = Column(String(32))
    kind = Column(String(24), nullable=False)
    address = Column(JSON)
    geo = Column(JSON)
    opened_on = Column(Date)
    status = Column(String(16), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    organization = relationship("Organization", back_populates="sites")

Organization.sites = relationship("Site", back_populates="organization")

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    full_name = Column(String(200), nullable=False)
    email = Column(String(200))
    phone_e164 = Column(String(20))
    picture_url = Column(Text)
    status = Column(String(16), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('org_id', 'email', name='unique_org_email'),
        UniqueConstraint('org_id', 'phone_e164', name='unique_org_phone'),
    )

class Role(Base):
    __tablename__ = "roles"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(64), nullable=False)
    description = Column(Text)
    
    __table_args__ = (
        UniqueConstraint('org_id', 'name', name='unique_org_role'),
    )

class UserRole(Base):
    __tablename__ = "user_roles"
    
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id = Column(String, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)

class RolePolicy(Base):
    __tablename__ = "role_policies"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(String, ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    resource = Column(String(64), nullable=False)
    action = Column(String(32), nullable=False)
    condition = Column(JSON)

class UserOAuthGoogle(Base):
    __tablename__ = "user_oauth_google"
    
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    google_sub = Column(String(128), nullable=False, unique=True)
    email = Column(String(200), nullable=False)
    last_login_at = Column(DateTime)

class UserOTP(Base):
    __tablename__ = "user_otp"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    phone_e164 = Column(String(20), nullable=False)
    otp_hash = Column(Text, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    attempts = Column(Integer, default=0)
    consumed_at = Column(DateTime)

class Space(Base):
    __tablename__ = "spaces"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(64), nullable=False)
    name = Column(String(128))
    kind = Column(String(24), nullable=False)
    floor = Column(String(32))
    building_block = Column(String(64))
    area_sqft = Column(Numeric(12, 2))
    beds = Column(Integer)
    baths = Column(Integer)
    attributes = Column(JSON)
    status = Column(String(24), default="available")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('org_id', 'site_id', 'code', name='unique_space_code'),
    )

class AssetCategory(Base):
    __tablename__ = "asset_categories"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(128), nullable=False)
    code = Column(String(32), unique=True)
    parent_id = Column(String, ForeignKey("asset_categories.id"))
    attributes = Column(JSON)

class Asset(Base):
    __tablename__ = "assets"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    space_id = Column(String, ForeignKey("spaces.id"))
    category_id = Column(String, ForeignKey("asset_categories.id"))
    tag = Column(String(64), nullable=False)
    name = Column(String(200), nullable=False)
    serial_no = Column(String(128))
    model = Column(String(128))
    manufacturer = Column(String(128))
    purchase_date = Column(Date)
    warranty_expiry = Column(Date)
    cost = Column(Numeric(14, 2))
    attributes = Column(JSON)
    status = Column(String(24), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('org_id', 'site_id', 'tag', name='unique_asset_tag'),
    )

class WorkOrder(Base):
    __tablename__ = "work_orders"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    asset_id = Column(String, ForeignKey("assets.id"))
    space_id = Column(String, ForeignKey("spaces.id"))
    title = Column(String(200), nullable=False)
    description = Column(Text)
    priority = Column(String(16), default="medium")
    type = Column(String(24), nullable=False)
    status = Column(String(24), default="open")
    due_at = Column(DateTime)
    assigned_to = Column(String, ForeignKey("users.id"))
    created_by = Column(String, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Guest(Base):
    __tablename__ = "guests"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    full_name = Column(String(200), nullable=False)
    email = Column(String(200))
    phone_e164 = Column(String(20))
    kyc = Column(JSON)

class Booking(Base):
    __tablename__ = "bookings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    guest_id = Column(String, ForeignKey("guests.id"))
    channel = Column(String(24), default="direct")
    status = Column(String(24), default="reserved")
    check_in = Column(Date, nullable=False)
    check_out = Column(Date, nullable=False)
    adults = Column(Integer, default=1)
    children = Column(Integer, default=0)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class BookingRoom(Base):
    __tablename__ = "booking_rooms"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    booking_id = Column(String, ForeignKey("bookings.id", ondelete="CASCADE"))
    space_id = Column(String, ForeignKey("spaces.id"))
    price_per_night = Column(Numeric(12, 2), nullable=False)
    status = Column(String(24), default="allocated")

class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    site_id = Column(String, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    customer_kind = Column(String(16), nullable=False)
    customer_id = Column(String, nullable=False)
    invoice_no = Column(String(64), nullable=False)
    date = Column(Date, nullable=False)
    due_date = Column(Date)
    status = Column(String(16), default="draft")
    currency = Column(String(8), default="INR")
    totals = Column(JSON)
    metadata = Column(JSON)
    
    __table_args__ = (
        UniqueConstraint('org_id', 'invoice_no', name='unique_org_invoice_no'),
    )

class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    invoice_id = Column(String, ForeignKey("invoices.id", ondelete="CASCADE"))
    code = Column(String(32))
    description = Column(Text)
    qty = Column(Numeric(14, 3), default=1)
    price = Column(Numeric(14, 2), nullable=False)
    tax_pct = Column(Numeric(5, 2), default=0)

class PaymentAR(Base):
    __tablename__ = "payments_ar"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    invoice_id = Column(String, ForeignKey("invoices.id"))
    method = Column(String(24))
    ref_no = Column(String(64))
    amount = Column(Numeric(14, 2), nullable=False)
    paid_at = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSON)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("orgs.id", ondelete="CASCADE"), nullable=False)
    actor_user_id = Column(String)
    resource = Column(String(64))
    resource_id = Column(String)
    action = Column(String(32))
    before = Column(JSON)
    after = Column(JSON)
    ts = Column(DateTime, default=datetime.utcnow)
    ip = Column(String)
    ua = Column(Text)