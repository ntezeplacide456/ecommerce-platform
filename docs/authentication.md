# Authentication

The platform uses one custom `accounts.User` identity. Email is the login identifier and passwords use Django's password hasher framework.

## Endpoints

- `POST /api/v1/auth/register/`
- `POST /api/v1/auth/verify-email/`
- `POST /api/v1/auth/resend-verification/`
- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/refresh/`
- `POST /api/v1/auth/logout/`
- `POST /api/v1/auth/password/forgot/`
- `POST /api/v1/auth/password/reset/`
- `POST /api/v1/auth/password/change/`

SimpleJWT provides short-lived access tokens and rotating refresh tokens. Persistent outstanding refresh tokens are stored by Django SimpleJWT; logout and password reset blacklist refresh tokens. Browser deployments should use HttpOnly, Secure cookies if this is adapted to cookie transport. The current API transport uses the `Authorization: Bearer` header and must not place credentials in WebSocket query strings.

Verification and password reset tokens are random 32-byte URLsafe values, stored as SHA-256 hashes. They expire and become single-use after verification or reset.
