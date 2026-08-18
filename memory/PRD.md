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

## Implemented (2026-06 — Alarm & Baseline Auditor)
- Live Alarm Sound: Web Audio square-wave beep (880Hz, 0.35s) fires once each time a parameter NEWLY enters critical zone; mute toggle in header (`alarm-mute-toggle`, Volume2/VolumeX).
- Baseline Auditor: panel with 3 baseline cards + source badge (PDF REFERENSI / OVERRIDE · nama senior) + original-PDF-values note on overridden params.
- Override lifecycle: operator proposes (PENDING) → Senior Engineer fills name + SETUJUI/TOLAK → only APPROVED overrides become active and drive warnings, health score, metric labels, and chart critical ReferenceLine.
- Backend: GET /api/baselines, GET/POST /api/baselines/overrides, POST /api/baselines/overrides/{id}/decision (Mongo collection `baseline_overrides`). Directional validation (e.g., lube critical must be < baseline).
- Tested: pytest 8/8 backend + Playwright full lifecycle, 100%/100% (iteration_3.json).

## Implemented (2026-06 — Chart visual edit)
- Trend chart shows a dot on every data point (yellow ring, activeDot on hover).
- X-axis dates formatted dd/mm/yy (id-ID) and chart data sorted chronologically by timestamp (was blind reverse).

## Implemented (2026-06 — Chart range filter + RUL prediction)
- 24H/7D/ALL chart range buttons actually filter data; 24H/7D bounded to [now-range, now] (no future PREDIKSI leak), 24H uses HH:mm labels, live simulation trail (max 120 pts) feeds the 24H view.
- Prediksi Sisa Umur panel: linear regression of each parameter vs running_hours → estimated hours remaining to critical threshold, rate per 100h, ETA date (via hours-per-day regression), tone coloring (<500h critical, <1500h warning), STABIL state when trend not degrading.
- Verified via screenshots (range switching + RUL values).

## Implemented (2026-06 — Jadwal Maintenance Otomatis)
- RUL suggestions turned into inspection tasks: due_date = ETA-to-critical minus 7 days (min tomorrow), synced per degrading parameter to Mongo `maintenance_tasks` (one doc/parameter).
- Backend: GET /api/maintenance/schedule, POST /api/maintenance/schedule/sync (upsert, preserves done), POST /api/maintenance/schedule/{param}/toggle.
- Frontend: SARAN INSPEKSI panel with checkbox rows — TERJADWAL → SELESAI + completion date + strikethrough, open-count chip, persists across reload, uncheck reopens.
- Tested: 6/6 new pytest (17/17 full backend suite) + Playwright toggle/persistence/regression, 100%/100% (iteration_4.json).

## Implemented (2026-06 — Nav scroll)
- Topbar nav buttons (Summary/Telemetry/Maintenance/Riwayat) now smooth-scroll to their sections (ids section-telemetry/-maintenance/-history; overview → top). "LIHAT SEMUA WARNING" and "VIEW LOG" buttons scroll too. `.panel{scroll-margin-top:88px}` offsets the sticky header. Verified via Playwright scroll positions.

## Implemented (2026-06 — RUL & schedule in PDF export)
- Print CSS: .dashboard-grid now display:block in print with only rul-panel & schedule-panel visible (others hidden); both styled white/black with borders, checkbox state + TERJADWAL/SELESAI tags printed.
- Fixed pre-existing print bug: `.panel` dark background leaked into print (base rule defined after old print rule) — strong overrides appended, Full History/Weekly now print white correctly. Verified via print-media emulation screenshots.

## Implemented (2026-06 — Health score forecast)
- Health panel shows "PROYEKSI SKOR HARI BERIKUTNYA": projected health % for H+1/3/7/14/30 with dates, computed from per-parameter linear slopes × hours-per-day, colored by projected severity level. Print-friendly styling included. Verified via screenshot (94→71% over 30 days).
- Forecast date picker (like daily-log filter): pick any future date → highlighted card shows projected score %, H+n, and severity tag (e.g., 01/02/27 → 0% KRITIS). Hidden in print; picker min = today.
- Cleaned leftover TEST_ override/telemetry docs from testing agent runs (app back to PDF-default baselines).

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
