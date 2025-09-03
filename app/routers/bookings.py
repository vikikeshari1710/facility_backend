from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import date

from app.database import get_db, Booking, BookingRoom, Guest
from app.models import BookingCreate, BookingResponse
from app.auth import get_current_user, check_permission, User

router = APIRouter()

@router.post("/", response_model=BookingResponse)
async def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(check_permission("bookings", "write")),
    db: Session = Depends(get_db)
):
    guest_id = booking_data.guest_id
    
    # Create guest if not provided
    if not guest_id and booking_data.guest_details:
        guest = Guest(
            id=str(uuid.uuid4()),
            org_id=current_user.org_id,
            site_id=booking_data.site_id,
            **booking_data.guest_details.dict()
        )
        db.add(guest)
        db.flush()
        guest_id = guest.id
    
    # Create booking
    booking = Booking(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        guest_id=guest_id,
        site_id=booking_data.site_id,
        check_in=booking_data.check_in,
        check_out=booking_data.check_out,
        adults=booking_data.adults,
        children=booking_data.children
    )
    
    db.add(booking)
    db.flush()
    
    # Add booking rooms
    for room_data in booking_data.rooms:
        booking_room = BookingRoom(
            id=str(uuid.uuid4()),
            booking_id=booking.id,
            **room_data.dict()
        )
        db.add(booking_room)
    
    db.commit()
    
    return BookingResponse(
        id=booking.id,
        status=booking.status,
        check_in=booking.check_in,
        check_out=booking.check_out
    )

@router.get("/", response_model=List[BookingResponse])
async def list_bookings(
    site_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    check_in: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(check_permission("bookings", "read")),
    db: Session = Depends(get_db)
):
    query = db.query(Booking).filter(Booking.org_id == current_user.org_id)
    
    if site_id:
        query = query.filter(Booking.site_id == site_id)
    if status:
        query = query.filter(Booking.status == status)
    if check_in:
        query = query.filter(Booking.check_in >= check_in)
    
    offset = (page - 1) * limit
    bookings = query.order_by(Booking.created_at.desc()).offset(offset).limit(limit).all()
    
    return [BookingResponse(
        id=booking.id,
        status=booking.status,
        check_in=booking.check_in,
        check_out=booking.check_out
    ) for booking in bookings]

@router.patch("/{booking_id}/checkin")
async def checkin_booking(
    booking_id: str,
    current_user: User = Depends(check_permission("bookings", "write")),
    db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.org_id == current_user.org_id
    ).first()
    
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    
    booking.status = "in_house"
    
    # Update room status
    db.query(BookingRoom).filter(
        BookingRoom.booking_id == booking_id
    ).update({"status": "occupied"})
    
    db.commit()
    
    return BookingResponse(
        id=booking.id,
        status=booking.status,
        check_in=booking.check_in,
        check_out=booking.check_out
    )