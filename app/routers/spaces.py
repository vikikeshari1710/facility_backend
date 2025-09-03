from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import datetime

from app.database import get_db, Space, AuditLog
from app.models import SpaceCreate, SpaceResponse, SpaceKind
from app.auth import get_current_user, check_permission, User

router = APIRouter()

@router.post("/", response_model=SpaceResponse)
async def create_space(
    space_data: SpaceCreate,
    current_user: User = Depends(check_permission("spaces", "write")),
    db: Session = Depends(get_db)
):
    space = Space(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        **space_data.dict()
    )
    
    db.add(space)
    db.flush()
    
    # Log audit
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        actor_user_id=current_user.id,
        resource="space",
        resource_id=space.id,
        action="create",
        after=space_data.dict()
    )
    db.add(audit_log)
    db.commit()
    
    return SpaceResponse(
        id=space.id,
        code=space.code,
        name=space.name,
        kind=space.kind,
        status=space.status
    )

@router.get("/", response_model=List[SpaceResponse])
async def list_spaces(
    site_id: Optional[str] = Query(None),
    kind: Optional[SpaceKind] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(check_permission("spaces", "read")),
    db: Session = Depends(get_db)
):
    query = db.query(Space).filter(Space.org_id == current_user.org_id)
    
    if site_id:
        query = query.filter(Space.site_id == site_id)
    if kind:
        query = query.filter(Space.kind == kind)
    if status:
        query = query.filter(Space.status == status)
    
    offset = (page - 1) * limit
    spaces = query.order_by(Space.created_at.desc()).offset(offset).limit(limit).all()
    
    return [SpaceResponse(
        id=space.id,
        code=space.code,
        name=space.name,
        kind=space.kind,
        status=space.status
    ) for space in spaces]

@router.get("/{space_id}", response_model=SpaceResponse)
async def get_space(
    space_id: str,
    current_user: User = Depends(check_permission("spaces", "read")),
    db: Session = Depends(get_db)
):
    space = db.query(Space).filter(
        Space.id == space_id,
        Space.org_id == current_user.org_id
    ).first()
    
    if not space:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Space not found"
        )
    
    return SpaceResponse(
        id=space.id,
        code=space.code,
        name=space.name,
        kind=space.kind,
        status=space.status
    )

@router.put("/{space_id}", response_model=SpaceResponse)
async def update_space(
    space_id: str,
    space_data: SpaceCreate,
    current_user: User = Depends(check_permission("spaces", "write")),
    db: Session = Depends(get_db)
):
    space = db.query(Space).filter(
        Space.id == space_id,
        Space.org_id == current_user.org_id
    ).first()
    
    if not space:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Space not found"
        )
    
    # Store old data for audit
    old_data = {
        "code": space.code,
        "name": space.name,
        "kind": space.kind,
        "status": space.status
    }
    
    # Update space
    for field, value in space_data.dict(exclude_unset=True).items():
        setattr(space, field, value)
    
    space.updated_at = datetime.utcnow()
    
    # Log audit
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        actor_user_id=current_user.id,
        resource="space",
        resource_id=space.id,
        action="update",
        before=old_data,
        after=space_data.dict()
    )
    db.add(audit_log)
    db.commit()
    
    return SpaceResponse(
        id=space.id,
        code=space.code,
        name=space.name,
        kind=space.kind,
        status=space.status
    )