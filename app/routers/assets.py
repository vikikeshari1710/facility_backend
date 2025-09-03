from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from app.database import get_db, Asset, AssetCategory, Space
from app.models import AssetCreate, AssetResponse
from app.auth import get_current_user, check_permission, User

router = APIRouter()

@router.post("/", response_model=AssetResponse)
async def create_asset(
    asset_data: AssetCreate,
    current_user: User = Depends(check_permission("assets", "write")),
    db: Session = Depends(get_db)
):
    asset = Asset(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        **asset_data.dict()
    )
    
    db.add(asset)
    db.commit()
    db.refresh(asset)
    
    return AssetResponse(
        id=asset.id,
        tag=asset.tag,
        name=asset.name,
        status=asset.status
    )

@router.get("/", response_model=List[AssetResponse])
async def list_assets(
    site_id: Optional[str] = Query(None),
    category_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(check_permission("assets", "read")),
    db: Session = Depends(get_db)
):
    query = db.query(Asset).filter(Asset.org_id == current_user.org_id)
    
    if site_id:
        query = query.filter(Asset.site_id == site_id)
    if category_id:
        query = query.filter(Asset.category_id == category_id)
    if status:
        query = query.filter(Asset.status == status)
    
    offset = (page - 1) * limit
    assets = query.order_by(Asset.created_at.desc()).offset(offset).limit(limit).all()
    
    return [AssetResponse(
        id=asset.id,
        tag=asset.tag,
        name=asset.name,
        status=asset.status
    ) for asset in assets]

@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    current_user: User = Depends(check_permission("assets", "read")),
    db: Session = Depends(get_db)
):
    asset = db.query(Asset).filter(
        Asset.id == asset_id,
        Asset.org_id == current_user.org_id
    ).first()
    
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found"
        )
    
    return AssetResponse(
        id=asset.id,
        tag=asset.tag,
        name=asset.name,
        status=asset.status
    )