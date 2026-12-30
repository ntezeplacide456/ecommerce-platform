# Multi-tenancy

Phase 1 uses PostgreSQL shared database/shared schema tenancy. Tenant-owned models reference a Business, and tenant-aware APIs resolve the business from the URL after authentication and then authorize membership and permissions.

The reusable permission check verifies active membership, active role, and the role permission set. Permission checks are cached for 60 seconds with keys scoped by business and user. Membership, role, permission, suspension, and disabled-user changes invalidate or bypass relevant checks.

Database queries on tenant resources must be scoped by `business_id` before serialization. The public-business queryset is a reusable eligibility boundary.

PostgreSQL Row-Level Security is a future option only after explicit tenant context, pooled connection behavior, and fail-closed policy tests are designed.
