---
name: loopdesign
description: "Perbaiki desain UI secara berulang berbasis render, gate deterministik, dan kritik red-team (maks 8 iterasi): cek .agikit/library/ terlebih dulu, shortlist komponen nyata dari design-assets, kunci kontrak DESIGN.md + banned patterns, ukur via ./scripts/design-loop.mjs, nilai dengan sub-agen agikit-design-critic (>= 8 di seluruh dimensi + 0 AI-slop), dan simpan section yang lolos ke .agikit/library/<section>/."
license: MIT
---

# Loopdesign: Siklus Desain UI Anti-Slop (Render → Gate → Kritik)

Desain dinilai dari **hasil render nyata** (screenshot + metrik DOM/kontras/perilaku), bukan dari klaim pada kode sumber. Satu siklus penuh berjalan maksimal **8 iterasi**, dan berhenti lebih awal apabila lolos dua gerbang atau terkena kondisi `HALT`.

## Prinsip Inti

- **Cek `.agikit/library/` lebih dulu:** Sebelum menulis komponen baru atau mengambil library luar, periksa `.agikit/library/` di workspace proyek. Pakai ulang section yang sudah terverifikasi jika cocok dengan kebutuhan.
- **Tanpa render, tidak ada kelulusan:** Seluruh pengukuran deterministik berjalan via [design-loop.mjs](./scripts/design-loop.mjs) dan disimpan ke `<workspace>/.tmp/loopdesign/` (bukan `/tmp`).
- **Maker ≠ Kritikus:** Kritikus adalah sub-agen read-only terpisah `agikit-design-critic` yang dipanggil lewat `invoke_subagent`. Ia hanya menerima paket bersih `criticInput()` (screenshot, temuan gate, perilaku, `direction`, `golden`, dan perbandingan `pairwise`), tanpa pernah membaca kode sumber Maker.
- **Konsultasi standar web modern:** Untuk pola HTML/CSS/JS modern, aksesibilitas, atau Core Web Vitals, rujuk plugin Marketplace `modern-web-guidance-plugin` (dan `chrome-devtools-plugin` untuk inspeksi DOM interaktif bila diperlukan).

## Pilih Jalur (Quick Polish vs Full Loop)

- **Quick Polish** (perbaikan terfokus pada 1 komponen yang sudah ada, penyesuaian spacing, kontras warna, atau tipografi minor): langsung periksa dan sunting komponen terkait, lalu lakukan **1x verifikasi visual/render**. Tidak wajib membuat shortlist 2 kandidat library dan tidak perlu menyimpan ke `.agikit/library/`.
- **Full Loop** (section baru, halaman landing, redesign, atau permintaan eksplisit gate kualitas): ikuti alur wajib di bawah hingga lulus gate deterministik & sub-agen kritikus.

## Alur Kerja Wajib (Per Section)

1. **Brief & Shortlist Komponen Nyata:**
   - Periksa `.agikit/library/`. Jika belum ada yang pas, gunakan [design-assets](../design-assets/SKILL.md) untuk memilih sumber komponen nyata (`ui.shadcn.com`, ReUI, Watermelon UI, Magic UI, dll.).
   - Buat shortlist **2 kandidat komponen terbaik per section** beserta alasannya, lalu tunggu konfirmasi pengguna bila ada pilihan arsitektural komponen sebelum merakit halaman.
2. **Kontrak Visual (`DESIGN.md` + Banned Patterns):**
   - Gunakan [design-md](../design-md/SKILL.md) untuk menulis `DESIGN.md` di workspace dengan label yang dibaca parser `parseDesignFile()`: `Arah:`, `Karakter:`, `Dunia:`, `Momen:`, `Rasa:`, `Palet:`, `Ruang:`, `Token:`, `Netral:`, `Tipografi:`, `Signature:`, `Banned Patterns:`, serta blok `behavior-contract`.
   - Rujukan kurasi warna dan spacing: [color-feel.md](./references/color-feel.md), [colour.md](./references/colour.md), [palettes.json](./references/palettes.json), [space.md](./references/space.md), dan [unslop-tokens.md](./references/unslop-tokens.md).
   - Jika membangun ulang situs referensi yang sudah tayang, ambil salinan statis terlebih dulu via [design-snapshot.mjs](./scripts/design-snapshot.mjs).
3. **Bangun Satu Section & Jalankan Gate Deterministik:**
   - Bangun satu section dengan mengganti seluruh nilai default komponen ke token `DESIGN.md`.
   - Jalankan mesin state deterministik:
     ```bash
     node ./scripts/design-loop.mjs --target <url-atau-file.html> --design DESIGN.md --workspace <workspace> --iteration <1..8> --max-iterations 8
     ```
   - Skrip ini menjalankan `measurePage`, `evaluateDesign`, `probeBehavior`, dan `defaultDoneGate` menggunakan profil Chrome terisolasi pada `127.0.0.1` (`cdp.mjs`), lalu mengeluarkan JSON status `DONE`, `CRITIC`, `PATCH`, atau `HALT` (exit code `2`).
4. **Evaluasi Sub-Agen `agikit-design-critic`:**
   - Panggil sub-agen `agikit-design-critic` melalui `invoke_subagent` dengan melampirkan paket `criticPacket` / screenshot di `<workspace>/.tmp/loopdesign/` dan skor/temuan gate.
   - Kritikus memberi skor `1–10` pada 5 dimensi (`type`, `spacing`, `color`, `layout`, `motion`) dan mendaftar hingga **5 pola AI-slop** yang masih tersisa.
5. **Perbaikan Berurutan (Patch Passes):**
   - Jika belum lulus, perbaiki mulai dari dimensi berskor terendah dan setiap pola AI-slop yang ditemukan, mengikuti urutan pass:
     `spacing → color → icons → copy → type → layout → details → visuals → motion`.
   - Rujuk [impeccable](../impeccable/SKILL.md) untuk audit craft UI dan [emil-design-eng](../emil-design-eng/SKILL.md) untuk kehalusan interaksi/mikro-transisi.

## Syarat Lolos & Penyimpanan `.agikit/library/<section>/`

Sebuah section **baru boleh disimpan** ke pustaka workspace apabila **kedua gerbang berikut terpenuhi**:
1. `./scripts/design-loop.mjs` mengembalikan `state: "DONE"` (`pass: true` pada Design-Gate + Behavior Probe + Done-Gate).
2. Sub-agen `agikit-design-critic` memberi skor `>= 8` pada seluruh 5 dimensi (`type`, `spacing`, `color`, `layout`, `motion`) dan daftar pola AI-slop berjumlah `0`.

Struktur simpan ke `.agikit/library/<section>/`:
- `code/` — sumber komponen/HTML/CSS section yang sudah lolos.
- `style.md` — ringkasan arah visual, token hex, tipografi, dan daftar *banned patterns* yang dipatuhi.
- `screenshot.jpg` — salinan render utama (`viewport-1440.jpg` dari `<workspace>/.tmp/loopdesign/`).
- `meta.json` — metadata terstruktur:
  ```json
  {
    "name": "<section-slug>",
    "kind": "ui",
    "createdAt": "<ISO-8601>",
    "scores": { "type": 8, "spacing": 8, "color": 8, "layout": 8, "motion": 8 },
    "source": "<relative-path-or-url>"
  }
  ```

## Perilaku Saat `HALT`

Loop berhenti dengan status `HALT` jika iterasi ke-8 tercapai, jumlah temuan tidak turun selama 2 transisi berturut-turut (`checkStuck`), atau terjadi 3 kegagalan beruntun (`anti-spin`). Saat `HALT`:
- **Jangan** menyimpan hasil ke `.agikit/library/`.
- Biarkan laporan dan tangkapan layar di `<workspace>/.tmp/loopdesign/` serta laporkan sisa temuan dan dimensi terlemah agar pengguna dapat meninjau atau membatalkan perubahan via Git (`git diff` / `git checkout`).

## Delegasi

| Kebutuhan | Rujukan |
|---|---|
| Shortlist komponen UI nyata | [design-assets](../design-assets/SKILL.md) |
| Format & label kontrak `DESIGN.md` | [design-md](../design-md/SKILL.md) |
| Review adegan 3D / Three.js | [loopdesign-3d](../loopdesign-3d/SKILL.md) |
| Craft & audit poles komponen | [impeccable](../impeccable/SKILL.md), [emil-design-eng](../emil-design-eng/SKILL.md) |
| Capture elemen live ke FigCraft | [figcraft-snapshot](../figcraft-snapshot/SKILL.md) |
