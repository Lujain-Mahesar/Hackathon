# Hisaab design system

Hisaab uses one warm editorial palette, one deep green accent and generous
spacing. Every token below is also defined in `assets/style.css`.

## Palette

| Token | Value | Use |
| --- | --- | --- |
| Paper | `#F5F0E6` | Page background |
| Surface | `#FCFAF5` | Cards, inputs, sidebar |
| Ink | `#1F2A24` | Primary text |
| Muted text | `#6E766F` | Secondary text and captions |
| Border | `#DDD5C4` | Hairlines and input borders |
| Accent deep green | `#1F4D3A` | Primary buttons and highlights |
| Accent hover | `#2A634B` | Primary button hover |
| Income green | `#3C7A5A` | Income values and success |
| Expense terracotta | `#B4533A` | Expenses and errors |
| Warning gold | `#C79A3B` | Warnings and chart accents |
| Text on dark green | `#F5F0E6` | Text on the green panel |

Rules: no purple, no blue gradients, no neon colours. Charts use only the
palette colours above.

## Fonts

- Headings and big numbers: **Fraunces** (serif).
- Body text, labels and buttons: **DM Sans** (sans).
- Icon fonts are never overridden (see `[data-testid="stIconMaterial"]` and
  `.material-symbols-rounded`).

## Spacing scale

`4, 8, 12, 16, 24, 32, 48` pixels. Use the smallest value that keeps the page
readable. Sections use 24 or 32, page edges use 48 on desktop.

## Shape and depth

- Cards and inputs use a 12px radius; the login card uses 14px.
- Borders are 1px solid `#DDD5C4`.
- Only very subtle shadows: `0 2px 12px rgba(31, 42, 36, 0.06)`.

## Components

- Primary button: deep green background, `#F5F0E6` text in every state.
- Secondary button: transparent with a deep green outline.
- Inputs: 52px high, cream surface, border turns deep green on focus.
- Tabs: muted labels, deep green selected label and underline.
