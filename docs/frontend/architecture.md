# Gura Go — Frontend Architecture

## Stack (locked)
- HTML5, CSS3, Vanilla JavaScript ES6+ ES modules
- Native browser APIs: Fetch, AbortController, Intl
- No React / Vue / Angular / jQuery / Bootstrap / Tailwind

## Location
- Templates: `templates/` (resolves via `TEMPLATES.DIRS`)
- Static: `static/` (resolves via `STATICFILES_DIRS`, WhiteNoise manifest)
- Docs: `docs/frontend/`
- Tests: `tests/frontend/`

## Layouts
- `base.html` — html shell, CSS links, config meta, skip-link
- `marketplace.html` — extends base; navbar + main + footer
- `dashboard.html` — extends base; Slate sidebar + topbar + Cool Cloud main
- `platform.html` (F6) — extends dashboard; admin nav

## CSS
- `tokens.css` — single source of brand + a11y neutrals
- `reset.css`, `typography.css`, `layout.css`, `utilities.css`
- `components/` — one file per component, prefixed by component name
- `pages/` — page-specific overrides, loaded via `{% block extra_css %}`

## JavaScript (F2+)
- `core/` — dom.js, events.js, state.js, safe-html.js, config.js
- `api/` — 18 resource modules + client.js
- `components/` — modal.js, toast.js, datatable.js, ...
- `pages/` — one entry module per page
- `stores/` — auth.store.js, business.store.js
- `utils/` — format.js, debounce.js, intl.js

## Auth strategy (from settings.py)
- Bearer JWT (`Authorization: Bearer <access>`)
- Access 15min, refresh 7d, rotating + blacklist
- Access token: in memory only (never persisted)
- Refresh token: `sessionStorage` (per-tab, cleared on close)
- Single-flight refresh coordinator; one retry on 401; no infinite loops
- No CSRF token on API calls (JWT, not session)
- Login throttle 5/min, refresh 10/min

## CSP
- F1 templates: no inline `<script>`, no inline `style=`
- Config passed via `<meta name="gura-api-base">` (read by `config.js`)
- `django-csp` recommended in `production.py` (see Phase F0 note)

## Same-origin vs split
- Default: same-origin (`/api/v1` relative)
- Split deploy: change `<meta name="gura-api-base">` value; no JS rework

## Blocked items (must not fake)
- Cart / checkout / orders / wishlist — no endpoints
- `products/<id>/media/upload/` — parser config conflict
- Public business profile — no dedicated endpoint
- Error envelope shape — custom `safe_exception_handler`
- Filter/sort query params — schema required before F2
- Permissions matrix — inspect role payload before F5
- Unread notification count — derive from list
- HTML URL names for `{% url %}` in `_sidebar.html` — need `config/urls.py` + HTML app urls