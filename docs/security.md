# Security foundation

## Secret management

The Django secret key and service credentials come from environment variables or the deployment secret manager. `.env` is ignored and must never be committed. Images contain no credentials.

## Production protections

Production enables secure cookies, HTTPS redirect, HSTS, strict referrer policy, nosniff, frame denial, proxy SSL handling, host validation, and explicit CSRF trusted origins. CORS has no wildcard defaults.

## API defaults

DRF uses JSON only and deny-by-default permissions. Health and OpenAPI documentation are explicitly public. Phase 1 authentication and authorization are explicit, deny-by-default boundaries.

SimpleJWT access tokens expire after 15 minutes and refresh tokens after seven days. Refresh rotation and blacklist-after-rotation are enabled. Password and verification/reset tokens are never stored in plaintext. Authentication endpoints use scoped throttles.

Business API routes resolve and authorize the business from the URL. Roles cannot contain platform permissions, and permission delegation requires the delegator to hold the permission. Audit logs are append-only through application behavior.

## Phase 2 catalog security

Product, category, attribute, variant, media, and inventory operations require authenticated active users and current business membership permissions. Public catalog querysets require approved/published business, published product, and PUBLIC visibility.

Idempotency keys are tenant-, actor-, method-, endpoint-, and payload-bound. Upload MIME types and sizes are server-validated, object names are server-generated, and media binaries remain outside PostgreSQL.

## Containers and infrastructure

Application containers run as a non-root user. Development Redis and PostgreSQL ports are bound to loopback. Redis is not used as the authority for business state or permissions. S3-compatible credentials are externalized.

## Sensitive data

Logs must not contain passwords, access tokens, API secrets, payment credentials, or sensitive personal data. Health responses do not expose infrastructure details.
