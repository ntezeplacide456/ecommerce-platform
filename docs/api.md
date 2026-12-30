# API guide

All application endpoints are below `/api/v1/`.

Examples:

```http
POST /api/v1/auth/register/
Authorization: not required
Content-Type: application/json

{"email":"owner@example.com","password":"StrongPassword123!","password_confirm":"StrongPassword123!","first_name":"Owner"}
```

```http
POST /api/v1/businesses/
Authorization: Bearer <access-token>

{"name":"Example Shop","contact_email":"shop@example.com","country":"US","city":"Seattle"}
```

```http
POST /api/v1/businesses/<business-id>/submit/
Authorization: Bearer <access-token>
```

Errors use consistent JSON responses. Unauthorized object access returns 403 or 404 according to whether existence should be hidden.
