# PRD — Main Engine Predictive Maintenance Dashboard

## Original problem statement
Buat dashboard monitoring predictive maintenance main engine kapal untuk project magang, menampilkan running hours, temperatur gas exhaust, lube oil pressure, vibration, warning maintenance, serta data simulasi mengikuti PDF terlampir.

## Architecture decisions
- React dashboard dengan FastAPI API dan MongoDB telemetry history.
- Frontend memakai REACT_APP_BACKEND_URL; backend memakai MONGO_URL dan DB_NAME yang sudah tersedia.
- Telemetry otomatis berjalan di browser setiap 4 detik dan pembacaan operator disimpan melalui POST /api/telemetry.
- Baseline acuan PDF: exhaust 350 C, lube oil 4.5 bar, vibration 2.0 mm/s; status degradasi normal <50%, peringatan 50–80%, kritis >80%.
- Health score komposit memakai parameter sensor dan kedekatan running-hours maintenance; threshold bersifat dapat dikonfigurasi.

## User personas
- Operator kapal/watchstander
- Teknisi mesin dan supervisor maintenance
- Mahasiswa magang yang membutuhkan dashboard demonstrasi

## Core requirements (static)
- Menampilkan running hours, exhaust gas temperature, lube oil pressure, vibration.
- Simulasi realtime dan input manual operator.
- Warning maintenance berbasis ambang dan skor gabungan.
- Grafik trend, health score, status, confidence, dan riwayat event.
- Bahasa Indonesia default dengan toggle Indonesia/English.

## What has been implemented
- 2026-08-10: Dashboard dark control-room responsive dengan overview strip, health score, telemetry cards, trend chart, warning rail, dan history table.
- 2026-08-10: Simulasi telemetry otomatis, mode operator, modal input operator, validasi angka non-negatif, konfirmasi tersimpan, dan error state.
- 2026-08-10: FastAPI endpoint GET /api/, GET /api/telemetry, POST /api/telemetry dengan response model dan serialisasi aman tanpa _id.
- 2026-08-10: Bilingual labels, ACK warning, metric selector, dan data-testid untuk flow utama.

## Prioritized backlog
- P0: Sambungkan sensor kapal/IoT nyata dan autentikasi operator.
- P1: Pengaturan threshold per parameter dari UI dan work order maintenance.
- P1: Export laporan PDF/CSV dan filter riwayat berdasarkan tanggal.
- P2: Root-cause analysis vibration/FFT dan model prediksi berbasis histori panjang.

## P0/P1/P2 remaining and next tasks
- P0 berikutnya: definisikan kontrak sensor dan validasi bersama teknisi kapal sebelum produksi.
- P1 berikutnya: tambah halaman Maintenance dan History terpisah dengan filter serta status pekerjaan.
- P2 berikutnya: kalibrasi model degradasi terhadap dataset operasional aktual.
