from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def paginate_query(query, page: int = 1, limit: int = 20):
    """Apply pagination to a SQLAlchemy query"""
    offset = (page - 1) * limit
    return query.offset(offset).limit(limit)

def build_filters(query, filters: Dict[str, Any]):
    """Apply filters to a SQLAlchemy query"""
    for key, value in filters.items():
        if value is not None and value != "":
            query = query.filter(getattr(query.column_descriptions[0]['type'], key) == value)
    return query

def log_audit(
    db: Session,
    org_id: str,
    actor_user_id: str,
    resource: str,
    resource_id: str,
    action: str,
    before: Optional[Dict[str, Any]] = None,
    after: Optional[Dict[str, Any]] = None
):
    """Log audit trail for database operations"""
    from app.database import AuditLog
    import uuid
    from datetime import datetime
    
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        org_id=org_id,
        actor_user_id=actor_user_id,
        resource=resource,
        resource_id=resource_id,
        action=action,
        before=before,
        after=after,
        ts=datetime.utcnow()
    )
    
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Audit log created: {action} on {resource} by {actor_user_id}")