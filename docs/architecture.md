# Architecture

## Modular monolith

The platform is structured as a modular Django monolith. Shared infrastructure lives in `common/`, Django settings are environment-specific, and future business domains will live in `apps/`. The modular boundary is intended to reduce deployment complexity while allowing later extraction into services when demonstrated by load or ownership needs.

## Phase 0 boundaries

Phase 0 provides configuration and infrastructure only. It does not create user, business, product, order, payment, promotion, or inventory models.

## Phase 1 foundation

Phase 1 adds a UUID custom user, hashed one-time verification/reset tokens, SimpleJWT authentication, platform roles and permissions, Business records and membership, business-scoped roles, invitations, audit logs, notifications, and authenticated notification WebSockets.

## Phase 2 catalog

Catalog tenants share the database but every product, category, attribute, variant, media record, and inventory row is business-scoped. Catalog mutations require Phase 1 membership and permission checks. Public catalog queries add an independent eligibility filter for business and product publication.

User, authentication, and authorization boundaries are split across `apps/accounts`, `apps/authentication`, `apps/authorization`, `apps/businesses`, `apps/memberships`, `apps/platform_management`, `apps/audit_logs`, and `apps/notifications`.

## Request flow

Nginx receives HTTP and WebSocket traffic. HTTP and WebSocket traffic reach Daphne; Django handles HTTP and Channels handles WebSocket protocol events. PostgreSQL is the authoritative relational database. Redis is partitioned logically for Django cache, Celery broker/results, and Channels. MinIO provides local S3-compatible media storage; production object storage must be managed by an external S3-compatible provider and optionally a CDN.

## Multi-tenant direction

Future businesses should share the application but isolate data at the query and authorization layers. Tenant identity must be derived from authenticated membership, never from a client-controlled value. Tenant-scoped managers/querysets, composite indexes, and explicit authorization checks will be introduced with business models. PostgreSQL row-level security may be evaluated after the application query model is stable.

## Custom user setup

Before creating the first application migration in Phase 1, add a custom `AbstractUser` or `AbstractBaseUser` model, configure `AUTH_USER_MODEL`, and remove no-migration assumptions. No application model in Phase 0 has a foreign key to `django.contrib.auth.models.User`.
