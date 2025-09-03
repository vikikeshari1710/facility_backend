from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from google.oauth2 import id_token
from google.auth.transport import requests
from twilio.rest import Client
import uuid
import random
import os
from datetime import datetime, timedelta

from app.database import get_db, User, UserOAuthGoogle, UserOTP
from app.models import OTPRequest, OTPVerify, GoogleAuthRequest, AuthResponse, UserResponse
from app.auth import create_access_token, get_password_hash, verify_password

router = APIRouter()

# Initialize Google OAuth
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

# Initialize Twilio
twilio_client = Client(
    os.getenv("TWILIO_ACCOUNT_SID"),
    os.getenv("TWILIO_AUTH_TOKEN")
)

@router.post("/google/callback", response_model=AuthResponse)
async def google_oauth_callback(
    request: GoogleAuthRequest,
    db: Session = Depends(get_db)
):
    try:
        # Verify Google token
        idinfo = id_token.verify_oauth2_token(
            request.token, 
            requests.Request(), 
            GOOGLE_CLIENT_ID
        )
        
        google_sub = idinfo['sub']
        email = idinfo['email']
        name = idinfo['name']
        picture = idinfo.get('picture')
        
        # Check if user exists
        existing_auth = db.query(UserOAuthGoogle).filter(
            UserOAuthGoogle.google_sub == google_sub
        ).first()
        
        if existing_auth:
            user = db.query(User).filter(User.id == existing_auth.user_id).first()
            
            # Update last login
            existing_auth.last_login_at = datetime.utcnow()
            db.commit()
        else:
            # Create new user
            user = User(
                id=str(uuid.uuid4()),
                org_id=request.org_id,
                full_name=name,
                email=email,
                picture_url=picture,
                status="active"
            )
            db.add(user)
            db.flush()
            
            # Link Google OAuth
            oauth_link = UserOAuthGoogle(
                user_id=user.id,
                google_sub=google_sub,
                email=email,
                last_login_at=datetime.utcnow()
            )
            db.add(oauth_link)
            db.commit()
        
        # Generate JWT
        access_token = create_access_token(
            data={"user_id": user.id, "org_id": user.org_id, "email": user.email}
        )
        
        return AuthResponse(
            access_token=access_token,
            user=UserResponse(
                id=user.id,
                full_name=user.full_name,
                email=user.email,
                phone_e164=user.phone_e164,
                picture_url=user.picture_url
            )
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google token"
        )

@router.post("/otp/request")
async def request_otp(
    request: OTPRequest,
    db: Session = Depends(get_db)
):
    try:
        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))
        otp_hash = get_password_hash(otp)
        
        # Store OTP in database
        otp_record = UserOTP(
            id=str(uuid.uuid4()),
            org_id=request.org_id,
            phone_e164=request.phone_e164,
            otp_hash=otp_hash,
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            attempts=0
        )
        db.add(otp_record)
        db.commit()
        
        # Send SMS via Twilio
        message = twilio_client.messages.create(
            body=f"Your verification code is: {otp}. Valid for 10 minutes.",
            from_=os.getenv("TWILIO_PHONE_NUMBER"),
            to=request.phone_e164
        )
        
        return {"message": "OTP sent successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send OTP"
        )

@router.post("/otp/verify", response_model=AuthResponse)
async def verify_otp(
    request: OTPVerify,
    db: Session = Depends(get_db)
):
    try:
        # Get latest OTP record
        otp_record = db.query(UserOTP).filter(
            UserOTP.phone_e164 == request.phone_e164,
            UserOTP.org_id == request.org_id,
            UserOTP.consumed_at.is_(None),
            UserOTP.expires_at > datetime.utcnow()
        ).order_by(UserOTP.created_at.desc()).first()
        
        if not otp_record:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # Check attempts limit
        if otp_record.attempts >= 3:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Request new OTP."
            )
        
        # Verify OTP
        if not verify_password(request.otp, otp_record.otp_hash):
            otp_record.attempts += 1
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid OTP"
            )
        
        # Mark OTP as consumed
        otp_record.consumed_at = datetime.utcnow()
        db.commit()
        
        # Check if user exists
        user = db.query(User).filter(
            User.org_id == request.org_id,
            User.phone_e164 == request.phone_e164,
            User.status == "active"
        ).first()
        
        if not user:
            # Create new user
            user = User(
                id=str(uuid.uuid4()),
                org_id=request.org_id,
                full_name=f"User {request.phone_e164}",
                phone_e164=request.phone_e164,
                status="active"
            )
            db.add(user)
            db.commit()
        
        # Generate JWT
        access_token = create_access_token(
            data={"user_id": user.id, "org_id": user.org_id, "email": user.email}
        )
        
        return AuthResponse(
            access_token=access_token,
            user=UserResponse(
                id=user.id,
                full_name=user.full_name,
                email=user.email,
                phone_e164=user.phone_e164,
                picture_url=user.picture_url
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OTP verification failed"
        )