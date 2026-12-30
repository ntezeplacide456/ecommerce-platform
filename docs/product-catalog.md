# Product catalog

Phase 2 adds tenant-owned products, categories, attributes, variants, media, inventory, public catalog queries, idempotency, and performance instrumentation.

## Products

Products use Decimal base prices and UUID identity. Slugs and SKUs are unique within a business. A product must belong to exactly one business and records creation and update actors.

## Publication

Public visibility requires an approved and published business, a published product, and PUBLIC visibility. HIDDEN and RESTRICTED products are excluded from public catalog querysets.

## Categories

Categories are tenant-owned hierarchies. Parent categories must belong to the same business. Maximum hierarchy depth is eight levels.

## Variants and pricing

Variant explicit prices override the resolved price. Otherwise, the resolved price is product base price plus variant adjustment. All calculations use Decimal.

## Media

Media metadata and object keys are server-owned. Upload requests validate MIME type and size; processing is dispatched to Celery. Storage credentials remain server-side.

## Inventory

Inventory adjustments are transactional and use `select_for_update()`. Stock movement records capture previous and next quantity and the actor.

## Idempotency

Mutation requests can use `Idempotency-Key`. PostgreSQL stores actor, business, method, canonical endpoint, payload hash, state, result status, and response. Same key plus same payload replays; different payload returns 409; in-progress operations return 409.

## Metrics

The protected `/api/v1/metrics/` endpoint exposes Prometheus-compatible HTTP counters and duration histograms. Labels use route templates, never user or tenant IDs.
