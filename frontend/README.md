# Mirador frontend

Next.js 16 interface of the Mirador threat analyzer.

## Design

A *mirador* is a lookout point. The interface borrows from what you find at one:
the engraved orientation table that names every summit on the horizon, and the
black-on-yellow trail sign.

- **Height means severity or rank.** On the home page, ten summits stand for the
  OWASP LLM Top 10 and the first rank is the highest. In a report, each threat is
  a summit and the most severe is the highest. In the list of reports, the same
  summits become small marks.
- **The drawings are code.** `lib/engraving.ts` draws them as SVG paths from a
  seed, on the server, with no image files.
- **Yellow, black, white.** Severity colors appear only on severity marks, next
  to a word or a count. One typeface, Overpass, served by the app itself.

Colors and type sizes live in `tailwind.config.ts`.

## Pages

| Route                | Purpose                                                                |
| -------------------- | ---------------------------------------------------------------------- |
| `/`                  | Product page: example report, how it works.                            |
| `/analyze`           | Description of the target, starts a run.                               |
| `/runs/[id]`         | Live run: agent at work, results so far, log (SSE).                    |
| `/reports/[id]`      | Summary of a completed run.                                            |
| `/history`           | Past reports, from `GET /reports`, filtered by severity or area.       |

## Stack

- **Next 16** App Router, TypeScript `strict`, server components by default.
- **Tailwind 3.4** for tokens and utilities. No component library.
- **Zod** schemas in `lib/schemas.ts` mirror the Pydantic models in
  `src/mirador/schemas/models.py` (single source of truth, no drift on parsing).
- **EventSource** (browser-native) for the SSE consumer in
  `lib/use-analyze-stream.ts`. No third-party SSE lib.

## Getting started

```bash
cd frontend
cp .env.local.example .env.local         # NEXT_PUBLIC_MIRADOR_API_URL=http://localhost:8000
npm install
npm run dev                              # → http://localhost:3000
```

The FastAPI backend must be running on the URL set in `.env.local`. Start it
from the repo root with `make dev` (or `uvicorn mirador.api.main:app --reload`).

CORS on the backend already whitelists `http://localhost:3000`
(see `src/mirador/api/main.py`).

## Scripts

| Command         | What it does                                |
| --------------- | ------------------------------------------- |
| `npm run dev`   | Next dev server with HMR.                   |
| `npm run build` | Production build (also runs `tsc`).         |
| `npm run start` | Serve the production build.                 |
| `npm run lint`  | `eslint`.                                   |
| `npm run typecheck` | `tsc --noEmit` (strict mode).           |

## File layout

```
frontend/
├── app/
│   ├── (landing)/page.tsx          Home
│   ├── (app)/                      Analyze, run, report, history
│   ├── api/[...path]/route.ts      Proxy to the private API
│   └── globals.css                 Base styles, signpost button
├── components/
│   ├── panorama/                   Engraved horizons and the lookout logo
│   ├── landing/                    Recorded run, benchmark
│   ├── run/                        Live run
│   ├── report/                     Report page
│   └── ui/summits.tsx              Small severity marks
└── lib/
    ├── engraving.ts                Generates the drawings
    ├── api.ts                      fetch wrappers (typed via Zod)
    ├── schemas.ts                  Zod mirrors of the Pydantic models
    └── use-analyze-stream.ts       EventSource hook
```

## Wiring the SSE stream

`useAnalyzeStream(target, sessionId)` opens an `EventSource` against
`GET /analyze/stream?target_description=…&session_id=…` and aggregates the
backend events into a single `StreamState` reducer:

- `started` → status becomes `streaming`, clock starts.
- `node_completed` → pull `plan_count`, `findings_count`,
  `threat_surfaces_count`, `iteration_count`, `critic_score`, `report_id`
  from `payload` (the backend only sends counters — never full objects).
- `error` → terminal, surfaced inline.
- `completed` → status flips, `LiveRun` opens
  `/reports/[reportId]` after 1.6 s.

The stream only announces finished steps. `components/run/progress.ts` works out
which agent is active, including when the critic sends the work back.

## Report exports

- **Word**: `GET /report/{id}/word` fills `src/mirador/export/template.docx`.
  Open that file in Word and edit its styles to change how reports look.
- **PDF**: "Save as PDF" opens the browser's print window. The print layout is
  the `@media print` block of `app/globals.css`.

## Home page animation

The lookout sweeps its lamp over the summits, and lights the one the visitor
selects. A wind moves the firs and the flag. It is all CSS in `globals.css`, with
a button to stop it, and it stays still under reduced motion.

## Scroll effects

The effects use CSS scroll-driven animations (`globals.css`). Browsers without
them, and visitors who ask for reduced motion, see the finished drawing. Only
the trail at the top of a report uses JavaScript.

## Known limitations / future backend work

- Analyses made before migration 005 only have a summary. Their report page
  lists the main attack paths, without evidence, mitigations or Word export.
- Auth: none yet. The current backend has no auth either; both will need
  to land together when we move past local dev.
