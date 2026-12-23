# CivicLens AI — Enterprise Design System

CivicLens AI follows a Swiss-editorial, civic-technology design system built for clarity, field accessibility, and municipal trust.

---

## 1. Color Tokens

| Role | Hex | Usage |
|---|---|---|
| **Primary Background** | `#F6F5F0` | Application canvas, warm neutral limestone surface |
| **Main Surface** | `#FFFFFF` | Cards, forms, tables, navigation rails, dialogs |
| **Subtle Surface** | `#EFECE4` | Map placeholder, secondary wells, hover backgrounds |
| **Primary Text** | `#202A27` | Headings, table copy, body text, strong labels |
| **Secondary Text** | `#727873` | Captions, metadata, timestamps, helper copy |
| **Primary Brand** | `#53665A` | Primary CTAs, active navigation states, bounding boxes (Road) |
| **Brand Hover** | `#435349` | Hover/pressed state for primary buttons |
| **Secondary Accent** | `#D9A441` | Notification unread dot, step indices, active map pin highlight |
| **Borders (Hairline)** | `#E5E5DF` | 1px card strokes, table gridlines, input outlines |
| **Success** | `#477B5C` | Resolved statuses, water leakage bounding boxes, checkmarks |
| **Warning** | `#C28A32` | Pending review badges, garbage detections, advisory alerts |
| **Danger** | `#B94B43` | Critical priority badges, rejected states, destructive delete actions |

### Visual Guardrails
- No purple/blue gradient backdrops or glowing neon buttons.
- Surface elevation is communicated via crisp `1px solid #E5E5DF` borders rather than heavy drop shadows or frosted glass.
- Radii remain understated (`4px`, `6px`, `8px`).

---

## 2. Typography

- **Display & Headings:** `Manrope` (`font-display`, weights `500`, `600`, `700`, `-0.02em` tracking)
- **Body & Form Controls:** `Inter` (`font-sans`, weights `400`, `500`, `600`, `700`)
- **Tabular Numerals:** `.tabular-nums` (`font-variant-numeric: tabular-nums`) applied to every metric strip, confidence score, table timestamp, bounding box coordinate, and chart axis.

### Scale & Hierarchy
- **Public Hero H1:** `30px` mobile → `36px` tablet → `42px` desktop (`leading-[1.14]`)
- **Workspace Page Title H1:** `20px` mobile → `24px` desktop (`font-bold`)
- **Section Heading H2:** `16px`–`20px` (`font-semibold`)
- **Body Copy:** `14px`–`16px`
- **Dense Metadata / Table Badges:** `12px`

---

## 3. Core Component Library (`frontend/src/components/`)

- `Primitives.tsx`:
  - `CivicLogo` — Crisp geometric lens-frame monogram + wordmark.
  - `Button` — Minimum `44px` touch target (`md`), variants: `primary`, `secondary`, `ghost`, `danger`, built-in loading spinner and focus rings.
  - `SurfaceCard` — Clean `#FFFFFF` card with `1px solid #E5E5DF` border.
  - `StatusBadge` / `PriorityBadge` / `CategoryBadge` — Semantic muted badges matching the status token map.
  - `ConfirmDialog` — Accessible modal dialog (`role="dialog"`, `aria-modal="true"`) protecting destructive delete operations.
  - `Skeleton` / `EmptyState` — Consistent loading placeholders and actionable empty states.
- `AppShell.tsx`:
  - Desktop (`>= 1024px`): Sticky left navigation rail (`256px`), unread notifications badge, role switcher for Admin (`Citizen View`).
  - Tablet & Mobile (`< 1024px`): Sticky top header with slide-out drawer + 5-tab fixed bottom navigation bar respecting `env(safe-area-inset-bottom)`.
- `AnnotatedImageViewer.tsx`:
  - Switchable `Side-by-Side`, `Annotated`, and `Original` comparison modes.
  - Vector SVG overlay aligned to native image pixel dimensions (`bbox_xyxy`), displaying class label, confidence percentage, detection count, and loaded model metadata.
- `ComplaintMap.tsx`:
  - Leaflet + OpenStreetMap wrapper supporting both read-only status-colored complaint markers and interactive click-to-pin coordinate capture.

---

## 4. Mobile-First Breakpoint Rules

| Viewport | Navigation | Tables / Lists | Grids |
|---|---|---|---|
| `360px` – `430px` (Mobile) | Sticky header + Drawer + 56px Bottom Bar | Card list layout with thumbnails & actions | Single-column forms, 2-col KPI strip |
| `768px` (Tablet) | Header + Drawer + Bottom Bar | Full horizontal-safe table | 2-column charts & form layouts |
| `1024px` – `1440px` (Desktop) | Persistent left sidebar rail | Full data table + pagination | 12-column editorial & ops grids |
