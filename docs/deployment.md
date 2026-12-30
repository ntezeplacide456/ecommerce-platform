# Production deployment

## Configuration

Set `DJANGO_SETTINGS_MODULE=config.settings.production`, provide a strong `DJANGO_SECRET_KEY`, set `DJANGO_ALLOWED_HOSTS`, configure `CSRF_TRUSTED_ORIGINS`, and configure CORS with explicit origins. Do not set wildcard origins.

Use an external PostgreSQL service and managed Redis where practical. Store secrets in a deployment secret manager. Do not bake credentials into images or Compose files.

## HTTPS

Terminate TLS at an external load balancer or Nginx. Configure trusted proxy headers only for known proxy networks. Set `SECURE_SSL_REDIRECT=true`, enable HSTS after TLS is verified, and maintain a certificate renewal process.

## Object storage

Set `AWS_S3_ENDPOINT_URL`, bucket, region, access key, and secret key for the managed S3-compatible provider. Set `CDN_DOMAIN` or `MEDIA_CDN_DOMAIN` to an HTTPS CDN hostname. The application supports local MinIO without a CDN.

Do not make the media bucket public unless that exposure is explicitly accepted. Prefer signed URLs for private media.

## Containers

Use `compose.prod.yaml` as a deployment reference. Add platform-specific secret injection and health probes. Production Nginx listens only on loopback in the reference and must be published behind a TLS reverse proxy or load balancer.

## Scaling

The web and worker services are stateless and can scale horizontally. PostgreSQL remains authoritative. Redis capacity and eviction policy must be sized for cache and messaging workloads. Use PgBouncer later if database connection count becomes a bottleneck.
