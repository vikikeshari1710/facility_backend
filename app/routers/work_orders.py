from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from app.database import get_db, WorkOrder
from app.models import WorkOrderCreate, WorkOrderResponse, Priority, WorkOrderType
from app.auth import get_current_user, check_permission, User

router = APIRouter()

@router.post("/", response_model=WorkOrderResponse)
async def create_work_order(
    work_order_data: WorkOrderCreate,
    current_user: User = Depends(check_permission("work_orders", "write")),
    db: Session = Depends(get_db)
):
    work_order = WorkOrder(
        id=str(uuid.uuid4()),
        org_id=current_user.org_id,
        created_by=current_user.id,
        **work_order_data.dict()
    )
    
    db.add(work_order)
    db.commit()
    db.refresh(work_order)
    
    return WorkOrderResponse(
        id=work_order.id,
        title=work_order.title,
        priority=work_order.priority,
        type=work_order.type,
        status=work_order.status
    )

@router.get("/", response_model=List[WorkOrderResponse])
async def list_work_orders(
    site_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    assigned_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(check_permission("work_orders", "read")),
    db: Session = Depends(get_db)
):
    query = db.query(WorkOrder).filter(WorkOrder.org_id == current_user.org_id)
    
    if site_id:
        query = query.filter(WorkOrder.site_id == site_id)
    if status:
        query = query.filter(WorkOrder.status == status)
    if assigned_to:
        query = query.filter(WorkOrder.assigned_to == assigned_to)
    
    offset = (page - 1) * limit
    work_orders = query.order_by(WorkOrder.created_at.desc()).offset(offset).limit(limit).all()
    
    return [WorkOrderResponse(
        id=wo.id,
        title=wo.title,
        priority=wo.priority,
        type=wo.type,
        status=wo.status
    ) for wo in work_orders]

@router.patch("/{work_order_id}/status")
async def update_work_order_status(
    work_order_id: str,
    status: str,
    current_user: User = Depends(check_permission("work_orders", "write")),
    db: Session = Depends(get_db)
):
    work_order = db.query(WorkOrder).filter(
        WorkOrder.id == work_order_id,
        WorkOrder.org_id == current_user.org_id
    ).first()
    
    if not work_order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order not found"
        )
    
    work_order.status = status
    work_order.updated_at = datetime.utcnow()
    db.commit()
    
    return WorkOrderResponse(
        id=work_order.id,
        title=work_order.title,
        priority=work_order.priority,
        type=work_order.type,
        status=work_order.status
    )