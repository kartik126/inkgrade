# Theme Rules — Modern Minimal

> This is the single source of truth for all visual design decisions in GradeAI.
> Every UI component, page, and element must follow these rules.
> Do not introduce colors, fonts, or spacing values not listed here.

---

## Design Philosophy

**Modern Minimal Academic** — Clean, airy, and trustworthy.
Feels like a tool teachers actually want to open every morning.
Inspired by Notion and Linear but grounded in an educational context.

Core principles:
- **Whitespace is content** — generous spacing communicates clarity and calm
- **Color carries meaning** — every color is semantic, never decorative
- **Typography does the heavy lifting** — hierarchy through size and weight, not decoration
- **AI is a tool, not the hero** — AI-generated content is clearly marked but never overwhelming
- **Data over chrome** — no decorative gradients, shadows, or flourishes

---

## Color System

### Brand Colors (Hardcoded — use these exact hex values)

```css
/* Primary — Navy Blue */
--brand-primary-900: #0F1E38;   /* Darkest — page titles, sidebar bg */
--brand-primary-800: #1B2A4A;   /* Main navy — primary text, buttons */
--brand-primary-700: #1B3A6B;   /* Nav active states */
--brand-primary-600: #2A4F8C;   /* Hover states */
--brand-primary-100: #D6E4F7;   /* Light tint — selected row bg */
--brand-primary-50:  #EEF3FA;   /* Lightest — KPI tile bg, hover bg */

/* Secondary — Forest Green (success, pass, positive) */
--brand-green-800:   #0D4A2A;   /* Dark green text on light bg */
--brand-green-700:   #1A6640;   /* Strong green — pass rate numbers */
--brand-green-600:   #1A7A55;   /* Green accents, borders */
--brand-green-100:   #D1EFE1;   /* Light green — pass badge bg */
--brand-green-50:    #E8F6EE;   /* Lightest green — success row tint */

/* Amber — Warning, pending, at-risk */
--brand-amber-800:   #7A3F00;   /* Dark amber text */
--brand-amber-700:   #9A5500;   /* Warning numbers */
--brand-amber-600:   #B86B00;   /* Amber accents */
--brand-amber-100:   #FDDCAA;   /* Warning badge bg */
--brand-amber-50:    #FFF4E0;   /* Warning row tint */

/* Red — Flagged, failed, critical */
--brand-red-800:     #7A1515;   /* Dark red text */
--brand-red-700:     #8C1A1A;   /* Failed score text */
--brand-red-100:     #FDDEDE;   /* Fail badge bg */
--brand-red-50:      #FEF2F2;   /* Flagged row tint */
```

### Neutral Palette

```css
/* Backgrounds */
--bg-page:       #F5F7FA;   /* Page/canvas background */
--bg-surface:    #FFFFFF;   /* Card and panel background */
--bg-subtle:     #F8F9FB;   /* KPI tiles, table headers, input bg */
--bg-hover:      #F3F5F8;   /* Row hover, button hover */

/* Borders */
--border-default: #EEF1F5;  /* Default card and table borders */
--border-strong:  #DDE2EA;  /* Emphasized borders, dividers */
--border-focus:   #1B3A6B;  /* Input focus ring */

/* Text */
--text-primary:   #1A2332;  /* Headings, primary labels */
--text-secondary: #4A5568;  /* Body text, descriptions */
--text-muted:     #9AA5B4;  /* Captions, metadata, placeholders */
--text-disabled:  #C5CDD6;  /* Disabled states */
```

### Semantic Color Mapping

| State | Background | Text | Border |
|---|---|---|---|
| Success / Pass | `--brand-green-50` | `--brand-green-700` | `--brand-green-100` |
| Warning / Pending | `--brand-amber-50` | `--brand-amber-700` | `--brand-amber-100` |
| Danger / Flagged | `--brand-red-50` | `--brand-red-700` | `--brand-red-100` |
| Info / Active | `--brand-primary-50` | `--brand-primary-800` | `--brand-primary-100` |
| Neutral | `--bg-subtle` | `--text-secondary` | `--border-default` |

### AI-Specific Colors

```css
/* AI confidence indicators and AI-generated content */
--ai-high-bg:    #EEF3FA;   /* Confidence >= 90% */
--ai-high-text:  #1B2A4A;
--ai-mid-bg:     #FFF4E0;   /* Confidence 70–89% */
--ai-mid-text:   #9A5500;
--ai-low-bg:     #FEF2F2;   /* Confidence < 70% → always flag */
--ai-low-text:   #8C1A1A;

/* Teacher override — visually distinct from AI grade */
--override-bg:   #F5F0FF;
--override-text: #5B21B6;
--override-border: #C4B5FD;
```

---

## Typography

### Font Stack

```css
/* Primary — all UI text */
font-family: 'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;

/* Monospace — scores, numbers, roll numbers */
font-family: 'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace;

/* Import in globals.css */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
```

### Type Scale

```css
/* Display — page hero numbers (e.g. large stat on dashboard) */
--text-display:    32px;   font-weight: 700;   line-height: 1.1;   color: --text-primary;

/* Heading 1 — page titles */
--text-h1:         22px;   font-weight: 700;   line-height: 1.2;   color: --text-primary;

/* Heading 2 — section titles, card headers */
--text-h2:         16px;   font-weight: 600;   line-height: 1.3;   color: --text-primary;

/* Heading 3 — subsection labels */
--text-h3:         13px;   font-weight: 600;   line-height: 1.4;   color: --text-secondary;
                           text-transform: uppercase;   letter-spacing: 0.5px;

/* Body — default text */
--text-body:       14px;   font-weight: 400;   line-height: 1.6;   color: --text-secondary;

/* Body Strong — emphasized body */
--text-body-strong: 14px;  font-weight: 500;   line-height: 1.6;   color: --text-primary;

/* Small — captions, metadata, timestamps */
--text-small:      12px;   font-weight: 400;   line-height: 1.5;   color: --text-muted;

/* Micro — badges, labels, table column headers */
--text-micro:      11px;   font-weight: 500;   line-height: 1;     color: --text-muted;
                           text-transform: uppercase;   letter-spacing: 0.4px;

/* Score — numeric grades (use monospace) */
--text-score:      14px;   font-weight: 600;   font-family: monospace;   color: --text-primary;

/* Score Large — stat cards */
--text-score-lg:   24px;   font-weight: 700;   font-family: monospace;   color: --brand-primary-800;
```

### Typography Rules
- Never go below 11px for any visible text
- Scores and roll numbers always use the monospace font stack
- Section labels (`--text-h3`) are always uppercase with letter-spacing — never use uppercase elsewhere
- No italic text in UI (only allowed in empty state messages)
- Max line length for any body text: 72 characters

---

## Spacing System

```css
/* Base unit: 4px */
--space-1:   4px;
--space-2:   8px;
--space-3:   12px;
--space-4:   16px;
--space-5:   20px;
--space-6:   24px;
--space-8:   32px;
--space-10:  40px;
--space-12:  48px;
--space-16:  64px;
```

### Spacing Rules
- Card internal padding: `--space-4` (16px) all sides
- Card gap in grids: `--space-3` (12px)
- Section vertical gap: `--space-6` (24px)
- Table row padding: `7px --space-3` (7px 12px)
- Form field gap: `--space-4` (16px)
- Page horizontal padding: `--space-6` (24px) on desktop, `--space-4` (16px) on mobile

---

## Border & Radius

```css
/* Borders — always 0.5px, never 1px except focus rings */
border: 0.5px solid var(--border-default);
border-emphasized: 0.5px solid var(--border-strong);
border-focus: 2px solid var(--border-focus);   /* inputs only */

/* Border radius */
--radius-sm:   4px;    /* Badges, chips, small tags */
--radius-md:   6px;    /* Buttons, inputs, small cards */
--radius-lg:   10px;   /* Main cards, panels */
--radius-xl:   14px;   /* Modal dialogs */
--radius-full: 9999px; /* Pills, avatar circles */
```

### Border Rules
- Never use `box-shadow` for elevation — use borders only
- Table rows: `border-top: 0.5px solid var(--border-default)` only (no side borders on rows)
- The only 2px border allowed: focused input rings and "featured" card accents

---

## Component Specifications

### KPI Stat Tile
```
Background:  --bg-subtle (#F8F9FB)
Border:      none
Radius:      --radius-md (6px)
Padding:     8px 12px
Value:       --text-score-lg, monospace, color varies by semantic
Label:       --text-micro (11px uppercase), color --text-muted
Delta:       12px, green/red with arrow prefix (▲ / ▼)
```

### Card
```
Background:  --bg-surface (#FFFFFF)
Border:      0.5px solid --border-default (#EEF1F5)
Radius:      --radius-lg (10px)
Padding:     16px
Header:      --text-h3 label + optional action button (right aligned)
```

### Data Table
```
Header row:  background --bg-subtle, --text-micro labels
Data rows:   background --bg-surface, hover → --bg-hover
Row border:  border-top 0.5px --border-default
Padding:     7px 12px per cell
Score col:   monospace font, right-aligned
Status col:  semantic badge (see Badge spec below)
Flagged row: background --brand-red-50, no other change
```

### Badge / Chip
```
Pass:    bg --brand-green-50,  text --brand-green-700,  border --brand-green-100
Warning: bg --brand-amber-50,  text --brand-amber-700,  border --brand-amber-100
Fail:    bg --brand-red-50,    text --brand-red-700,    border --brand-red-100
Info:    bg --brand-primary-50, text --brand-primary-800, border --brand-primary-100
Neutral: bg --bg-subtle,       text --text-muted,       border --border-default

Font:    --text-micro (11px, uppercase, letter-spacing 0.4px)
Padding: 2px 7px
Radius:  --radius-sm (4px)
Border:  0.5px solid (color from above)
```

### AI Confidence Badge
```
High (≥90%): bg --ai-high-bg,  text --ai-high-text
Mid (70–89): bg --ai-mid-bg,   text --ai-mid-text
Low (<70):   bg --ai-low-bg,   text --ai-low-text  ← always show "Review needed"

Prefix text: always starts with "AI · " to identify source
Example: "AI · 94% confident"
```

### Teacher Override Indicator
```
When a grade has been overridden by teacher:
- Score text: color --override-text (#5B21B6)
- Add small tag: bg --override-bg, text --override-text, border --override-border
- Tag text: "Overridden" in --text-micro style
- Never hide or minimize this — overrides must be visually obvious
```

### Buttons
```
Primary:
  background: --brand-primary-800 (#1B2A4A)
  text: white, 14px, weight 500
  radius: --radius-md
  padding: 8px 16px
  hover: --brand-primary-900
  disabled: opacity 0.4

Secondary (outline):
  background: transparent
  border: 0.5px solid --border-strong
  text: --text-primary, 14px, weight 500
  radius: --radius-md
  padding: 8px 16px
  hover: bg --bg-hover

Danger:
  background: --brand-red-50
  border: 0.5px solid --brand-red-100
  text: --brand-red-700
  hover: background --brand-red-100

Ghost (table row actions):
  background: transparent, no border
  text: --text-muted
  hover: text --text-primary, bg --bg-hover
  size: 12px, padding 4px 8px
```

### Navigation (Top Bar)
```
Background:   --bg-surface (#FFFFFF)
Border-bottom: 0.5px solid --border-default
Height:        52px
Logo:          Inter 700, 14px, color --brand-primary-800, letter-spacing 0.5px
Logo accent:   "AI" portion in --brand-green-600
Nav items:     Inter 400, 13px, color --text-muted
Nav active:    Inter 500, 13px, color --brand-primary-800, underline in --brand-green-600 (1.5px, bottom)
Nav dot:       8px circle, --brand-primary-800 (used as logo punctuation only)
```

### Sidebar (if used)
```
Width:          220px (expanded), 52px (collapsed)
Background:     --brand-primary-800 (#1B2A4A)
Item text:      Inter 400, 13px, color rgba(255,255,255,0.65)
Item active:    Inter 500, color white, bg rgba(255,255,255,0.10), radius --radius-md
Item hover:     bg rgba(255,255,255,0.06)
Section label:  --text-micro, color rgba(255,255,255,0.35)
Divider:        0.5px solid rgba(255,255,255,0.12)
```

### Form Inputs
```
Height:        36px
Background:    --bg-surface
Border:        0.5px solid --border-strong
Radius:        --radius-md
Font:          Inter 400, 14px, --text-primary
Placeholder:   --text-muted
Focus border:  2px solid --brand-primary-700
Label:         Inter 500, 13px, --text-primary, 6px above input
Error state:   border 0.5px solid --brand-red-700, error text 12px --brand-red-700 below
```

### Progress Bar (per-question scores)
```
Track:    height 4px, bg --bg-subtle (#F8F9FB), radius 2px
Fill:     height 4px, radius 2px
          High (>= 75%): --brand-primary-800
          Mid  (50–74%): --brand-amber-600
          Low  (< 50%):  --brand-red-700
```

### Student Avatar
```
Size:         28px (table), 40px (profile)
Shape:        circle (radius --radius-full)
Background:   --brand-primary-50 (#EEF3FA)
Text:         initials (2 chars), Inter 600, 11px/14px, --brand-primary-800
No images — always use initials
```

---

## Layout Grid

```
Max content width:  1280px
Page padding:       24px (desktop), 16px (mobile)
Main grid:          12 columns, 24px gap
Dashboard layout:   Sidebar (220px) + Main content (flex: 1)
Card grid:          4 columns desktop → 2 tablet → 1 mobile
KPI row:            Always 4 tiles in one row on desktop
```

---

## Iconography

- Library: `lucide-react` (consistent with the minimal aesthetic)
- Size: 16px default, 20px for nav icons, 14px for inline/button icons
- Color: inherits from parent text color — never set icon color separately
- Never use filled icons — outline only
- No decorative icons — every icon must carry functional meaning

---

## Motion & Animation

```css
/* Transition — all interactive elements */
transition: all 150ms ease;

/* Hover lift — not used (no shadows in this theme) */

/* Page transitions — subtle fade */
animation: fadeIn 200ms ease;
@keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

/* Loading skeleton */
animation: shimmer 1.5s ease infinite;
background: linear-gradient(90deg, --bg-subtle, --bg-hover, --bg-subtle);
```

Animation rules:
- Duration max: 200ms for micro-interactions, 300ms for page transitions
- Easing: always `ease` or `ease-out` — never `linear` or `bounce`
- No animations on data (tables, charts) — only on layout elements

---

## Do / Don't Quick Reference

| Do | Don't |
|---|---|
| Use `--bg-subtle` for KPI tiles | Use colored backgrounds for stat cards |
| Uppercase + letter-spacing for section labels | Use uppercase anywhere else |
| Monospace for all score values | Use Inter for scores |
| 0.5px borders on all cards | Use box-shadow for card elevation |
| Show "AI · X% confident" on every AI grade | Hide AI confidence from teacher |
| Purple (`--override-*`) for overridden grades | Style overrides same as AI grades |
| `lucide-react` outline icons at 16px | Mix icon libraries or use filled icons |
| `--brand-green-600` underline for active nav | Use background highlight for active nav item |
| Flagged rows: `--brand-red-50` row background | Use red text alone without background tint |
| Inter font for all UI text | Use system fonts or Google Fonts alternatives |

---

## Tailwind Config (tailwind.config.ts)

```typescript
import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  '#EEF3FA',
          100: '#D6E4F7',
          600: '#2A4F8C',
          700: '#1B3A6B',
          800: '#1B2A4A',
          900: '#0F1E38',
        },
        success: {
          50:  '#E8F6EE',
          100: '#D1EFE1',
          600: '#1A7A55',
          700: '#1A6640',
          800: '#0D4A2A',
        },
        warning: {
          50:  '#FFF4E0',
          100: '#FDDCAA',
          600: '#B86B00',
          700: '#9A5500',
          800: '#7A3F00',
        },
        danger: {
          50:  '#FEF2F2',
          100: '#FDDEDE',
          700: '#8C1A1A',
          800: '#7A1515',
        },
        override: {
          bg:     '#F5F0FF',
          border: '#C4B5FD',
          text:   '#5B21B6',
        },
        surface: '#FFFFFF',
        subtle:  '#F8F9FB',
        page:    '#F5F7FA',
        hover:   '#F3F5F8',
      },
      borderColor: {
        DEFAULT: '#EEF1F5',
        strong:  '#DDE2EA',
      },
      borderWidth: {
        DEFAULT: '0.5px',
      },
      fontFamily: {
        sans: ['Inter', 'SF Pro Display', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      fontSize: {
        'display': ['32px', { lineHeight: '1.1', fontWeight: '700' }],
        'h1':      ['22px', { lineHeight: '1.2', fontWeight: '700' }],
        'h2':      ['16px', { lineHeight: '1.3', fontWeight: '600' }],
        'h3':      ['13px', { lineHeight: '1.4', fontWeight: '600' }],
        'body':    ['14px', { lineHeight: '1.6', fontWeight: '400' }],
        'small':   ['12px', { lineHeight: '1.5', fontWeight: '400' }],
        'micro':   ['11px', { lineHeight: '1',   fontWeight: '500' }],
      },
      spacing: {
        '1': '4px', '2': '8px', '3': '12px', '4': '16px',
        '5': '20px', '6': '24px', '8': '32px', '10': '40px',
      },
      borderRadius: {
        'sm': '4px', 'md': '6px', 'lg': '10px', 'xl': '14px',
      },
      boxShadow: {
        none: 'none',
      },
    },
  },
  plugins: [],
}

export default config
```

---

## Global CSS (globals.css)

```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

:root {
  --bg-page: #F5F7FA;
  --bg-surface: #FFFFFF;
  --bg-subtle: #F8F9FB;
  --bg-hover: #F3F5F8;
  --border-default: #EEF1F5;
  --border-strong: #DDE2EA;
  --border-focus: #1B3A6B;
  --text-primary: #1A2332;
  --text-secondary: #4A5568;
  --text-muted: #9AA5B4;
  --text-disabled: #C5CDD6;
}

body {
  background: var(--bg-page);
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  color: var(--text-secondary);
  -webkit-font-smoothing: antialiased;
}

* { box-sizing: border-box; }
```
