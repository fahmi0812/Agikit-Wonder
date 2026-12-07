# Lumitome CAD & Teknik Sipil (`lumi-cad-sipil`)

Plugin global Antigravity / Lumitome untuk pemodelan Teknik Sipil, CAD, DXF, Engineering Drawing, STEP parts, DFM (Design for Manufacturing), Text-to-CAD, dan Solidcraft (Rust Parametric CAD).

## Fitur Utama & Skill Tersedia
1. **`cad`**: Panduan pemodelan CAD umum, arsitektur geometri, dan manajemen proyek CAD.
2. **`dxf`**: Pembuatan, pembacaan, dan manipulasi file DXF untuk denah, layout, dan skema manufaktur 2D.
3. **`engineering-drawing`**: Pembuatan gambar teknik standar industri, anotasi, toleransi, lembar kerja (sheet API), dan proyeksi ortogonal.
4. **`step-parts`**: Unduh, validasi, dan integrasi komponen mekanik/sipil berstandar STEP.
5. **`dfm`**: Analisis Design for Manufacturing (CNC, Injection Molding, Sheet Metal) untuk memastikan kelayakan produksi komponen.
6. **`text-to-cad`**: Integrasi LLM dan prompt engineering untuk menerjemahkan natural language menjadi model CAD parametrik.
7. **`solidcraft`**: Workflow pemodelan CAD parametrik berbasis Rust (`tangency-labs/solidcraft`), assembly hierarkis, dan verifikasi programatik.

## Struktur Direktori
- `skills/`: Kumpulan modul skill CAD & teknik sipil.
- `assets/`: Aset visual plugin (`logo.svg`).
- `plugin.json`: Konfigurasi manifest plugin.
