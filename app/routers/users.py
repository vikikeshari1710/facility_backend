from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db, User, UserRole, Role
from app.models import UserResponse
from app.auth import get_current_user, check_permission

router = APIRouter()

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return UserResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        phone_e164=current_user.phone_e164,
        picture_url=current_user.picture_url
    )

@router.put("/me", response_model=UserResponse)
async def update_user_profile(
    full_name: str = None,
    email: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if full_name:
        current_user.full_name = full_name
    if email:
        current_user.email = email
    
    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    
    return UserResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        phone_e164=current_user.phone_e164,
        picture_url=current_user.picture_url
    )

@router.get("/", response_model=List[UserResponse])
async def list_users(
    current_user: User = Depends(check_permission("users", "read")),
    db: Session = Depends(get_db)
):
    users = db.query(User).filter(
        User.org_id == current_user.org_id
    ).order_by(User.created_at.desc()).all()
    
    return [UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone_e164=user.phone_e164,
        picture_url=user.picture_url
    ) for user in users]