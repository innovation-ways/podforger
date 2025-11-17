# Admin User Setup Guide

This guide explains how to set up admin users and troubleshoot authentication issues in the PodForger admin interface.

## Quick Start

### Creating the First Admin User

After setting up the database (running migrations), create an admin user:

```bash
cd backend
python -m scripts.create_admin_user
```

**Default Credentials:**
- Email: `admin@podforger.local`
- Password: `admin123`

⚠️ **IMPORTANT**: Change the default password after first login!

### Custom Admin User

Set environment variables to customize the admin user:

```bash
export ADMIN_EMAIL="your-email@example.com"
export ADMIN_PASSWORD="your-secure-password"
export ADMIN_FIRST_NAME="Your"
export ADMIN_LAST_NAME="Name"

python -m scripts.create_admin_user
```

## Admin Authentication Flow

### How It Works

1. User navigates to `http://localhost:3000/admin`
2. React-Admin login form sends credentials to `/auth/jwt/login`
3. FastAPI-Users validates credentials and returns JWT token
4. React-Admin stores token in localStorage
5. Subsequent API requests include `Authorization: Bearer <token>` header
6. Admin endpoints verify token and check admin role via RBAC

### Authentication Architecture

```
Frontend (React-Admin)
    ↓ POST /auth/jwt/login
FastAPI-Users Backend
    ↓ Validates credentials
    ↓ Returns JWT token
Frontend stores token
    ↓ GET /api/v1/admin/podcasts (with Authorization header)
Admin Endpoint
    ↓ Router dependency: require_admin
    ↓ Validates JWT token (current_active_user)
    ↓ Checks RBAC role (has_role SYSTEM_ADMIN)
    ↓ Returns data if authorized
```

## Troubleshooting 401 Unauthorized

### Symptom

Browser console shows:
```
GET http://localhost:8000/api/v1/admin/podcasts?limit=10&page=1&sort_field=title&sort_order=ASC 401 (Unauthorized)
```

### Common Causes & Solutions

#### 1. No Admin User Exists

**Diagnosis:**
```bash
# Connect to database
psql -U podforger -d podforger -h localhost -p 5432

# Check if any admin users exist
SELECT id, email, is_superuser, role FROM users WHERE is_superuser = true OR role = 'admin';
```

**Solution:**
```bash
# Create admin user
cd backend
python -m scripts.create_admin_user
```

#### 2. Invalid JWT Token

**Diagnosis:**
- Token expired (1 hour lifetime)
- Secret key mismatch between sessions
- Token corrupted in localStorage

**Solution:**
1. Clear browser localStorage:
   ```javascript
   // In browser console
   localStorage.clear()
   ```

2. Log in again through the admin interface

3. Check JWT secret key is consistent:
   ```bash
   # In .env file
   echo $SECRET_KEY
   ```

#### 3. Authorization Header Not Sent

**Diagnosis:**
Check Network tab in browser DevTools:
- Request Headers should include: `Authorization: Bearer eyJ...`

**Solution:**
Verify React-Admin data provider is configured correctly:

```typescript
// frontend/src/admin/dataProvider.ts
const httpClient = (url, options = {}) => {
  const token = localStorage.getItem('auth');
  const headers = new Headers({
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
  });

  return fetchUtils.fetchJson(url, { ...options, headers });
};
```

#### 4. User is Not Admin

**Diagnosis:**
```sql
SELECT id, email, is_superuser, role FROM users WHERE email = 'your-email@example.com';
```

**Solution:**
```sql
-- Promote user to admin
UPDATE users
SET is_superuser = true, role = 'admin'
WHERE email = 'your-email@example.com';
```

Or use the admin creation script:
```bash
export ADMIN_EMAIL="your-email@example.com"
python -m scripts.create_admin_user
```

#### 5. CORS Issues

**Diagnosis:**
Browser console shows CORS errors:
```
Access to fetch at 'http://localhost:8000/api/v1/admin/podcasts' from origin 'http://localhost:3000' has been blocked by CORS policy
```

**Solution:**
Check CORS configuration in `backend/app/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Admin Role Requirements

For a user to access admin endpoints, they must meet **one** of these criteria:

1. **Superuser flag**: `is_superuser = true`
2. **Admin role**: `role = 'admin'`

### RBAC Role Check (from `app/services/rbac_service.py`)

```python
async def has_role(self, user_id: int, role: Role) -> bool:
    # ...
    if role == Role.SYSTEM_ADMIN:
        return user.is_superuser or user.role == "admin"
```

## Manual Admin User Creation (SQL)

If the Python script doesn't work, create admin user manually:

```sql
-- 1. Hash your password (use Python)
-- python -c "from app.auth.password import hash_password; print(hash_password('your-password'))"

-- 2. Insert admin user
INSERT INTO users (
    email,
    hashed_password,
    first_name,
    last_name,
    role,
    is_active,
    is_verified,
    is_superuser,
    created_date,
    updated_date
) VALUES (
    'admin@podforger.local',
    '$2b$12$...',  -- Use hashed password from step 1
    'Admin',
    'User',
    'admin',
    true,
    true,
    true,
    NOW(),
    NOW()
);
```

## Testing Admin Access

### 1. Test Login Endpoint

```bash
curl -X POST http://localhost:8000/auth/jwt/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@podforger.local&password=admin123"
```

Expected response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 2. Test Admin Endpoint with Token

```bash
TOKEN="<access_token_from_above>"

curl -X GET "http://localhost:8000/api/v1/admin/podcasts?limit=10&page=1" \
  -H "Authorization: Bearer $TOKEN"
```

Expected response:
```json
{
  "items": [...],
  "total": 5
}
```

### 3. Test Admin RBAC Check

```bash
# Get current user info
curl -X GET http://localhost:8000/users/me \
  -H "Authorization: Bearer $TOKEN"
```

Expected response should include:
```json
{
  "id": 1,
  "email": "admin@podforger.local",
  "is_superuser": true,
  "role": "admin",
  ...
}
```

## Security Best Practices

### Production Deployment

1. **Change Default Credentials**
   ```bash
   export ADMIN_EMAIL="secure-email@yourdomain.com"
   export ADMIN_PASSWORD="$(openssl rand -base64 32)"
   python -m scripts.create_admin_user
   ```

2. **Use Strong JWT Secret**
   ```bash
   # Generate secure secret
   openssl rand -hex 32

   # Set in .env
   SECRET_KEY="your-generated-secret"
   ```

3. **Enable HTTPS**
   - Use reverse proxy (nginx/Caddy)
   - Configure SSL/TLS certificates
   - Update CORS to use https:// origins

4. **Limit Admin Access**
   ```python
   # In backend/app/main.py
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["https://admin.yourdomain.com"],  # Specific admin domain
       allow_credentials=True,
       allow_methods=["GET", "POST", "PUT", "DELETE"],  # Explicit methods
       allow_headers=["Authorization", "Content-Type"],  # Explicit headers
   )
   ```

5. **Monitor Admin Activity**
   - Check logs for admin actions:
     ```bash
     docker logs podforger-backend | grep "admin_podcasts"
     ```

## Common Errors & Solutions

| Error Code | Message | Solution |
|------------|---------|----------|
| 401 | Unauthorized | Check JWT token validity, ensure user is logged in |
| 403 | Admin access required | Verify user has admin role or is_superuser |
| 404 | Podcast not found | Check podcast_id exists in database |
| 422 | Validation Error | Check query parameters (limit, page, sort_field) |

## References

- **Admin Endpoint**: `backend/app/api/v1/admin/podcasts.py`
- **RBAC Service**: `backend/app/services/rbac_service.py`
- **Auth Backend**: `backend/app/auth/backend.py`
- **Permissions**: `backend/app/auth/permissions.py`
- **Admin Creation Script**: `backend/scripts/create_admin_user.py`
- **Tests**: `backend/tests/integration/api/test_admin_podcasts_api.py`
