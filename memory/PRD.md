# Predictive Maintenance Dashboard — Main Engine Kapal

## Original Problem Statement
Buatkan dashboard monitoring predictive maintenance main engine kapal untuk project magang, menampilkan running hours, temperatur gas exhaust, lube oil pressure, vibration, hingga warning maintenance. Jadikan web app yang bisa dipakai; data mengikuti PDF referensi user.

## Architecture
- **Frontend**: React (single-file `App.js`) + Recharts for trend chart + Lucide icons + Axios.
- **Backend**: FastAPI (`server.py`) with `/api/telemetry` GET & POST, Motor async Mongo driver, Pydantic v2 models.
- **DB**: MongoDB collection `telemetry` — fields: id, timestamp, source, running_hours, exhaust_temp, lube_pressure, vibration, note.
- **Persistence**: MongoDB (`MONGO_URL`, `DB_NAME` from env only).

## Baselines (per PDF)
- Exhaust temp: 350 °C baseline / 450 °C critical
- Lube oil pressure: 4.5 bar baseline / 3.5 bar critical
- Vibration: 2.0 mm/s baseline / 6.0 mm/s critical
- Running hours degrade factor > 10,000 h

## User Personas
1. **Cadet / Operator** – logs manual readings, marks repairs.
2. **Chief Engineer** – reviews history, weekly summary, exports PDF for report.
3. **Dosen pembimbing / examiner** – reads exported PDF report.

## Core Requirements (static)
- Realtime-ish simulation of live signals (auto-updates every 4s).
- Manual operator input mode with validation (non-negative).
- Warning maintenance panel with severity tags (NORMAL / WARNING / CRITICAL).
- Trend chart with critical threshold reference line.
- Engine health score with weighted degradation.
- Repair action with operator note that resets baselines and logs PEMULIHAN entry.
- Full History table with date + status filters.
- Weekly Summary (min/max/avg per week).
- PDF export via `window.print()` with print-only CSS.
- Bahasa Indonesia / English toggle.

## Implemented (2026-02-18)
- Dashboard, telemetry cards, health score, trend chart, warning panel.
- Simulasi & OPERATOR mode toggle.
- Operator input modal + POST /api/telemetry persistence.
- PERBAIKI header button (quick reset) + repair modal with jenis perbaikan + nama operator.
- Full History table with date + status filter + row count indicator.
- Weekly Summary cards (avg / min / max).
- PDF export via browser print (print-only CSS strips nav, actions, backdrop).
- Bilingual labels (ID/EN).
- Backend pytest suite 3/3 passing; frontend Playwright 95% passing.

## Backlog
- **P1**: Backend `/api/summary/weekly` endpoint so PDF matches server-authoritative aggregation.
- **P1**: Toast reappear on repair-save (Playwright missed it — cosmetic, but harden).
- **P2**: Operator auth so `nama operator` auto-fills.
- **P2**: Split `App.js` into components (`HistoryTable`, `WeeklySummary`, `RepairModal`).
- **P2**: Chart panel explicit min-height to silence recharts width(-1) warnings.
- **P2**: Range validation on operator inputs (currently only non-negative).

## Known Notes
- `App.js` is intentionally dense (single file, ~50 lines) — future refactor listed above.
- PDF export is client-side `window.print()`; if the user wants a server-generated PDF later, add `reportlab` or `weasyprint` on backend.
