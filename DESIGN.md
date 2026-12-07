# Restock design system

**Direction: a practical shop tool, warm and calm.** Restock should feel like
the back-office software a shop owner already trusts: a warm paper-white page,
dark ink text, **one** blue action colour, and the product itself (the
forecast chart and the "order this many" card) as the main visual. Headlines
use a friendly serif so the app feels human, not like a generic dashboard.

Patterns we learn from, without copying branding: Shopify admin (calm
surfaces, product first, plain verbs on buttons), Square for retail (big
numbers people can act on), Wise (one strong colour, bold plain headline,
pill buttons). This direction was chosen from general knowledge of those
products, not from a live side-by-side comparison.

Avoid: purple/blue gradients, glass effects, emoji as icons, gradient text,
three identical feature cards, everything centred, raw ML terms on the main page.

## Colour (each colour has one job)

| Token | Value | Role |
|---|---|---|
| `--ink` | `#16181d` | Headings and body text |
| `--ink-2` | `#4b5160` | Secondary text, labels |
| `--ink-3` | `#6b7180` | Hints, captions (≥4.5:1 on page) |
| `--page` | `#fbfaf7` | Page background (warm paper) |
| `--surface` | `#ffffff` | Cards, tables, chart panels |
| `--line` | `#e7e4dc` | Borders, dividers |
| `--primary` | `#1d4ed8` | Buttons, links, selected options, the forecast line |
| `--primary-dark` | `#1a3fae` | Button hover |
| `--primary-soft` | `#eaf0fd` | Selected option fill, forecast range band |
| `--up` | `#0f7a3d` on `#e8f5ee` | "Going up" trend chip (always with ↑ and the word) |
| `--down` | `#b42318` on `#fdeceb` | "Going down" trend chip (with ↓ and the word) |
| `--steady` | `#4b5160` on `#f0eee8` | "Steady" trend chip (with → and the word) |

Chart: real past sales in `--ink`, forecast in `--primary`, the likely range as a `--primary-soft` band.

## Typography

* **Fraunces** 600 for the hero and section headings (serif, warm); **Inter** 400/500/600 for everything else, including numbers (tabular figures).
* Scale (px / line height): 50/1.05 hero (34 on mobile) · 30/1.15 h2 · 20/1.3 h3 · 18/1.55 lead · 16/1.6 body · 14/1.5 small · 12/1.4 caption (uppercase, +0.06em).
* Big numbers (units to order): Inter 600, 40px, tabular.
* Body never below 16px; text blocks max 64ch.

## Spacing and layout

* 4-based scale: 4, 8, 12, 16, 24, 32, 48, 72.
* Content width 1120px; section spacing 72px (48px on mobile).
* Hero: text left, animated product preview right (stacks on mobile).
* Main flow is three numbered steps on one page: pick your data → see the forecast → get your order list.

## Shape and depth

* Radius: 10px inputs, chips and small tiles; 16px cards; 999px buttons.
* One shadow, only on the hero preview and the order card: `0 1px 2px rgba(22,24,29,.06), 0 10px 28px rgba(22,24,29,.07)`.

## Components

* **Primary button:** blue pill, white text, 48px tall; hover `--primary-dark`; 3px focus ring `#1d4ed855`; disabled 40% opacity. Labels are verbs: "Show my forecast", "Download order list".
* **Secondary button:** white pill, 1px `--line` border, ink text.
* **Choice chips** (stock level Lean / Balanced / Safe): large tappable options, label plus a one-line hint; the selected one gets `--primary-soft` fill and a blue border.
* **Inputs:** 48px, 10px radius, `--line` border, blue focus ring, helper text under the field.
* **Order card:** product name, big "order N units" number, "about X a week", trend chip, one sentence of reason.
* **Steps:** numbered 1-2-3 (number in a blue-outlined circle), not identical cards.
* **Footer:** one small `--ink-3` line: data source, licence, "demo - check numbers before you order".

## Imagery, icons, motion

* Icons: simple 1.75px-stroke line icons (inline SVG), never emoji.
* Imagery: the product itself (an animated forecast-and-order preview). No stock photos.
* Motion: one hero loop (about 8 s): past sales bars draw in → forecast line and range appear → the order card slides up with its number counting. 200 ms ease-out for hover and selection. Respect `prefers-reduced-motion` (show the final frame, no loop).
