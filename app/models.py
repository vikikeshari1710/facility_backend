from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

class SpaceKind(str, Enum):
    room = "room"
    apartment = "apartment"
    shop = "shop"
    office = "office"
    warehouse = "warehouse"
    meeting_room = "meeting_room"
    hall = "hall"
    common_area = "common_area"
    parking = "parking"

class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class WorkOrderType(str, Enum):
    corrective = "corrective"
    preventive = "preventive"
    inspection = "inspection"
    project = "project"

# Request Models
class OTPRequest(BaseModel):
    phone_e164: str = Field(..., regex=r'^\+[1-9]\d{1,14}$')
    org_id: str

class OTPVerify(BaseModel):
    phone_e164: str = Field(..., regex=r'^\+[1-9]\d{1,14}$')
    otp: str = Field(..., min_length=6, max_length=6)
    org_id: str

class GoogleAuthRequest(BaseModel):
    token: str
    org_id: str

class SpaceCreate(BaseModel):
    site_id: str
    code: str = Field(..., max_length=64)
    name: Optional[str] = Field(None, max_length=128)
    kind: SpaceKind
    floor: Optional[str] = Field(None, max_length=32)
    building_block: Optional[str] = Field(None, max_length=64)
    area_sqft: Optional[float] = Field(None, gt=0)
    beds: Optional[int] = Field(None, ge=0)
    baths: Optional[int] = Field(None, ge=0)
    attributes: Optional[Dict[str, Any]] = None

class AssetCreate(BaseModel):
    site_id: str
    space_id: Optional[str] = None
    category_id: Optional[str] = None
    tag: str = Field(..., max_length=64)
    name: str = Field(..., max_length=200)
    serial_no: Optional[str] = Field(None, max_length=128)
    model: Optional[str] = Field(None, max_length=128)
    manufacturer: Optional[str] = Field(None, max_length=128)
    purchase_date: Optional[date] = None
    warranty_expiry: Optional[date] = None
    cost: Optional[float] = Field(None, gt=0)
    attributes: Optional[Dict[str, Any]] = None

class WorkOrderCreate(BaseModel):
    site_id: str
    asset_id: Optional[str] = None
    space_id: Optional[str] = None
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    priority: Priority = Priority.medium
    type: WorkOrderType
    due_at: Optional[datetime] = None
    assigned_to: Optional[str] = None

class GuestDetails(BaseModel):
    full_name: str
    email: Optional[EmailStr] = None
    phone_e164: Optional[str] = None
    kyc: Optional[Dict[str, Any]] = None

class BookingRoom(BaseModel):
    space_id: str
    price_per_night: float = Field(..., gt=0)

class BookingCreate(BaseModel):
    site_id: str
    guest_id: Optional[str] = None
    guest_details: Optional[GuestDetails] = None
    check_in: date
    check_out: date
    adults: int = Field(1, ge=1)
    children: int = Field(0, ge=0)
    rooms: List[BookingRoom] = Field(..., min_items=1)

class InvoiceLineItem(BaseModel):
    code: Optional[str] = Field(None, max_length=32)
    description: Optional[str] = None
    qty: float = Field(1, gt=0)
    price: float = Field(..., gt=0)
    tax_pct: float = Field(0, ge=0, le=100)

class InvoiceCreate(BaseModel):
    site_id: str
    customer_kind: str = Field(..., regex=r'^(resident|partner|guest)$')
    customer_id: str
    line_items: List[InvoiceLineItem] = Field(..., min_items=1)

class PaymentCreate(BaseModel):
    method: str = Field(..., max_length=24)
    ref_no: Optional[str] = Field(None, max_length=64)
    amount: float = Field(..., gt=0)
    metadata: Optional[Dict[str, Any]] = None

# Response Models
class UserResponse(BaseModel):
    id: str
    full_name: str
    email: Optional[str]
    phone_e164: Optional[str]
    picture_url: Optional[str]
    
    class Config:
        from_attributes = True

class AuthResponse(BaseModel):
    access_token: str
    user: UserResponse

class SpaceResponse(BaseModel):
    id: str
    code: str
    name: Optional[str]
    kind: str
    status: str
    
    class Config:
        from_attributes = True

class AssetResponse(BaseModel):
    id: str
    tag: str
    name: str
    status: str
    
    class Config:
        from_attributes = True

class WorkOrderResponse(BaseModel):
    id: str
    title: str
    priority: str
    type: str
    status: str
    
    class Config:
        from_attributes = True

class BookingResponse(BaseModel):
    id: str
    status: str
    check_in: date
    check_out: date
    
    class Config:
        from_attributes = True

class InvoiceResponse(BaseModel):
    id: str
    invoice_no: str
    status: str
    totals: Optional[Dict[str, Any]]
    
    class Config:
        from_attributes = True