from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
import os
from dotenv import load_dotenv

from app.database import engine, Base
from app.routers import auth, users, spaces, assets, bookings, invoices, work_orders

load_dotenv()

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Property Management API",
    description="Multi-tenant Property + Facility + Hotel Management Backend",
    version="1.0.0"
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": "2025-01-09T00:00:00Z",
        "services": {
            "auth": "integrated",
            "facility": "integrated"
        }
    }

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["authentication"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(spaces.router, prefix="/spaces", tags=["spaces"])
app.include_router(assets.router, prefix="/assets", tags=["assets"])
app.include_router(bookings.router, prefix="/bookings", tags=["bookings"])
app.include_router(invoices.router, prefix="/invoices", tags=["invoices"])
app.include_router(work_orders.router, prefix="/work-orders", tags=["work-orders"])

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=True
    )