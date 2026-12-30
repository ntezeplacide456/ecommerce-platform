# Performance baseline

## Objectives

The target P95 is under 30 ms for lightweight cached endpoints under a defined load profile. This is an objective, not a guarantee. Security and correctness take precedence over latency.

## Baseline measures

Measure separately:

- PostgreSQL connectivity latency
- Redis cache latency
- End-to-end health/API latency
- WebSocket ping/pong latency

Record test environment, hardware, concurrency, request count, duration, P50, P95, P99, error rate, and application logs.

## Load testing

Start the local stack and run:

```bash
locust -f tests/performance/locustfile.py --host=http://localhost
```

Use the Locust web UI or headless mode for repeatable runs. Save raw output and environment metadata with benchmark reports. Do not report a result until it is measured.

No Phase 1 benchmark or P50/P95/P99 result has been fabricated. Run representative auth, profile, notification, and permission scenarios after database and Redis sizing are stable.

## Phase 2 instrumentation

Catalog HTTP operations emit request counters and duration histograms. Database queries are indexed around business/status, business/slug, product/variant, category parent, and inventory movement patterns. Cache keys include tenant and product context where applicable.

No Phase 2 load benchmark or P95 latency claim is reported until a reproducible workload is executed.

## Optimization direction

Keep endpoints small, cache only safe derived data, use connection health and pooling, batch work to Celery, avoid N+1 queries, and use database EXPLAIN ANALYZE for future query changes. Tenant scoping must remain explicit and must not trade correctness for cache performance.
