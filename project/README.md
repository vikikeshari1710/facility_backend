# Property Management Microservice Backend

A comprehensive multi-tenant property + facility + hotel management system built with Node.js microservices and PostgreSQL.

## Architecture

- **Auth Service** (Port 3001): Authentication, user management, RBAC
- **Facility Service** (Port 3002): Property, asset, booking, billing management
- **Database**: PostgreSQL via Supabase with Row Level Security
- **Authentication**: Google OAuth + Twilio SMS OTP

## Features

### Authentication & Authorization
- Google OAuth integration
- SMS OTP via Twilio
- JWT-based session management
- Role-based access control (RBAC)
- Attribute-based access control (ABAC)

### Multi-tenant Architecture
- Organization-based isolation
- Row Level Security (RLS)
- Site-based data segmentation

### Property Management
- Unified space model (rooms, apartments, shops, offices)
- Asset management with maintenance tracking
- Work order management system
- Preventive maintenance scheduling

### Hotel Management
- Rate plans and dynamic pricing
- Booking and reservation system
- Guest management with KYC
- Folio-based billing
- Housekeeping management

### Commercial Leasing
- Tenant and lease management
- CAM (Common Area Maintenance) billing
- Revenue sharing calculations

### Billing & Invoicing
- Multi-entity invoicing
- Tax management (GST-ready)
- Payment tracking
- Accounts receivable

## Setup

1. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   ```

2. Set up Supabase:
   - Click "Connect to Supabase" button in the top right
   - Update the Supabase configuration in `.env`

3. Configure external services:
   - Google OAuth credentials
   - Twilio account for SMS OTP

4. Install dependencies:
   ```bash
   npm install
   ```

5. Run database migrations in Supabase dashboard

## Running Services

### Development (All services)
```bash
npm run dev
```

### Individual Services
```bash
# Auth service only
npm run auth

# Facility service only  
npm run facility
```

## API Endpoints

### Auth Service (Port 3001)
- `POST /auth/google/callback` - Google OAuth login
- `POST /auth/otp/request` - Request SMS OTP
- `POST /auth/otp/verify` - Verify SMS OTP
- `GET /users/me` - Get current user profile
- `PUT /users/me` - Update user profile

### Facility Service (Port 3002)
- `GET|POST /spaces` - Manage spaces/rooms
- `GET|POST /assets` - Asset management
- `GET|POST /work-orders` - Work order system
- `GET|POST /bookings` - Hotel bookings
- `GET|POST /invoices` - Billing and invoicing

## Database Schema

The system uses a comprehensive PostgreSQL schema with:
- 25+ tables covering all business domains
- Multi-tenant isolation via `org_id`
- Row Level Security (RLS) policies
- JSONB fields for extensibility
- Complete audit trail

## Security Features

- JWT authentication with role-based permissions
- Row Level Security for multi-tenant data isolation
- Input validation and sanitization
- Rate limiting and security headers
- Comprehensive audit logging

## Documentation

API documentation is available at `http://localhost:3000/docs` when running the gateway service.