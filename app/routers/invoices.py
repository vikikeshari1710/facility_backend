from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import date, datetime, timedelta

from app.database import get_db, Invoice, InvoiceLine, PaymentAR
from app.models import InvoiceCreate, InvoiceResponse, PaymentCreate
from app.auth import get_current_user, check_permission, User

router = APIRouter()

@router.post("/", response_model=InvoiceResponse)
async def create_invoice(
    invoice_data: InvoiceCreate,
    current_user: User = Depends(check_permission("invoices", "write")),
    db: Session = Depends(get_db)
):
    # Generate invoice number
    invoice_no = f"INV-{int(datetime.now().timestamp())}"
    
    # Calculate totals
    subtotal = 0
    total_tax = 0
    
    for item in invoice_data.line_items:
        line_total = item.qty * item.price
        line_tax = line_total * (item.tax_pct / 100)
        subtotal += line_total
        total_tax += line_tax
    
    grand_total = subtotal + total_tax
    
    # Create invoice
    invoice = Invoice(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        site_id=invoice_data.site_id,
        customer_kind=invoice_data.customer_kind,
        customer_id=invoice_data.customer_id,
        invoice_no=invoice_no,
        date=date.today(),
        due_date=date.today() + timedelta(days=30),
        totals={
            "subtotal": float(subtotal),
            "tax": float(total_tax),
            "grand": float(grand_total)
        }
    )
    
    db.add(invoice)
    db.flush()
    
    # Add line items
    for item_data in invoice_data.line_items:
        line_item = InvoiceLine(
            id=str(uuid.uuid4()),
            invoice_id=invoice.id,
            **item_data.dict()
        )
        db.add(line_item)
    
    db.commit()
    
    return InvoiceResponse(
        id=invoice.id,
        invoice_no=invoice.invoice_no,
        status=invoice.status,
        totals=invoice.totals
    )

@router.get("/", response_model=List[InvoiceResponse])
async def list_invoices(
    site_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    customer_kind: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(check_permission("invoices", "read")),
    db: Session = Depends(get_db)
):
    query = db.query(Invoice).filter(Invoice.org_id == current_user.org_id)
    
    if site_id:
        query = query.filter(Invoice.site_id == site_id)
    if status:
        query = query.filter(Invoice.status == status)
    if customer_kind:
        query = query.filter(Invoice.customer_kind == customer_kind)
    
    offset = (page - 1) * limit
    invoices = query.order_by(Invoice.date.desc()).offset(offset).limit(limit).all()
    
    return [InvoiceResponse(
        id=invoice.id,
        invoice_no=invoice.invoice_no,
        status=invoice.status,
        totals=invoice.totals
    ) for invoice in invoices]

@router.post("/{invoice_id}/payments")
async def record_payment(
    invoice_id: str,
    payment_data: PaymentCreate,
    current_user: User = Depends(check_permission("invoices", "write")),
    db: Session = Depends(get_db)
):
    # Verify invoice exists
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.org_id == current_user.org_id
    ).first()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    
    # Create payment record
    payment = PaymentAR(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        invoice_id=invoice_id,
        **payment_data.dict()
    )
    
    db.add(payment)
    
    # Check if invoice is fully paid
    total_payments = db.query(PaymentAR).filter(
        PaymentAR.invoice_id == invoice_id
    ).all()
    
    paid_amount = sum(p.amount for p in total_payments) + payment_data.amount
    grand_total = invoice.totals.get("grand", 0) if invoice.totals else 0
    
    if paid_amount >= grand_total:
        invoice.status = "paid"
    else:
        invoice.status = "partial"
    
    db.commit()
    
    return {"message": "Payment recorded successfully", "payment_id": payment.id}