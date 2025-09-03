# Property Management System - Python FastAPI Backend

A comprehensive multi-tenant property + facility + hotel management system built with Python FastAPI and SQLite.

## Architecture

- **Unified API**: Single FastAPI application with modular routers
- **Database**: SQLite with SQLAlchemy ORM
- **Authentication**: Google OAuth + Twilio SMS OTP
- **Authorization**: Role-based access control (RBAC)

## Features

### Authentication & Authorization
- Google OAuth integration
- SMS OTP via Twilio
- JWT-based session management
- Role-based access control (RBAC)
- Attribute-based access control (ABAC)

### Multi-tenant Architecture
- Organization-based isolation
- SQLite with proper data segmentation

### Property Management
- Unified space model (rooms, apartments, shops, offices)
- Asset management with maintenance tracking
- Work order management system
- Preventive maintenance scheduling

### Hotel Management
- Booking and reservation system
- Guest management with KYC
- Folio-based billing

### Commercial Leasing
- Tenant and lease management
- Revenue sharing calculations

### Billing & Invoicing
- Multi-entity invoicing
- Tax management
- Payment tracking
- Accounts receivable

## Setup

1. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure external services in `.env`:
   - Google OAuth credentials
   - Twilio account for SMS OTP

4. Run the application:
   ```bash
   python -m uvicorn app.main:app --reload --port 8000
   ```

## API Endpoints

### Authentication
- `POST /auth/google/callback` - Google OAuth login
- `POST /auth/otp/request` - Request SMS OTP
- `POST /auth/otp/verify` - Verify SMS OTP

### User Management
- `GET /users/me` - Get current user profile
- `PUT /users/me` - Update user profile
- `GET /users/` - List users (admin only)

### Facility Management
- `GET|POST /spaces` - Manage spaces/rooms
- `GET|POST /assets` - Asset management
- `GET|POST /work-orders` - Work order system
- `GET|POST /bookings` - Hotel bookings
- `GET|POST /invoices` - Billing and invoicing

## Database

The system uses SQLite with SQLAlchemy ORM, providing:
- 15+ tables covering all business domains
- Multi-tenant isolation via `org_id`
- Complete audit trail
- JSONB-like functionality for extensibility

## Security Features

- JWT authentication with role-based permissions
- Multi-tenant data isolation
- Input validation with Pydantic
- Comprehensive audit logging

## Testing

Run tests with:
```bash
pytest
```

## API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Development

The application uses:
- **FastAPI**: Modern, fast web framework
- **SQLAlchemy**: Python SQL toolkit and ORM
- **Pydantic**: Data validation using Python type annotations
- **SQLite**: Lightweight, serverless database
- **JWT**: Secure token-based authentication