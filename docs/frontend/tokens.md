# Gura Go — Design Tokens

## Brand palette (mandatory 60/30/10)

| Token | Hex | Allocation | Used for |
|---|---|---|---|
| `--color-primary` | `#FF5F1F` | 60% | Hero, campaigns, promo strips, featured sections, selected nav |
| `--color-secondary` | `#555963` | 30% | Nav, footer, sidebar, structure, metadata |
| `--color-surface` | `#F4F5F7` | 10% | Cards, forms, price info, modal content |

## Contrast-verified pairings

| Foreground | Background | Ratio | WCAG |
|---|---|---|---|
| `#1A1C1F` | `#F4F5F7` | 15.8:1 | AAA |
| `#4A4E57` | `#F4F5F7` | 7.5:1 | AAA |
| `#F4F5F7` | `#555963` | 5.4:1 | AA |
| `#111111` | `#FF5F1F` | 6.4:1 | AA |
| `#FF5F1F` | `#FFFFFF` | 2.9:1 | ✗ text — decorative/icon only |
| `#FFFFFF` | `#B3261E` | 6.4:1 | AA |
| `#0B63CE` focus ring | all 3 brand + white | ≥3:1 | AA (UI) |

## Rules
1. Never place small text directly on Neon Orange. Use `--color-text-on-orange` (`#111`) or move text into a contrasting island.
2. Body text on Cool Cloud or white uses `--color-text` / `--color-text-muted`.
3. Text on Slate Gray uses `--color-text-on-dark`.
4. Focus ring is `--color-focus-ring` (`#0B63CE`) — visible on all brand surfaces.
5. Disabled states use `--color-disabled-*` — never brand colors.
6. Orange allocation may exceed 60% on promotional pages (hero, campaign) but never at the cost of readability.
7. Dashboards favor Cool Cloud surfaces over orange (productivity > brand weight).