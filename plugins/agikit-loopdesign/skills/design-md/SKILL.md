---
name: design-md
description: "Menyusun kontrak visual DESIGN.md (arah estetika, Karakter/Dunia/Momen, Rasa, palet 60-30-10, token CSS, netral tint, tipografi, banned patterns, dan behavior-contract) sesuai format parser parseDesignFile() milik loopdesign."
license: MIT
---

# DESIGN.md Contract Writer

Gunakan skill ini **sebelum menulis CSS atau JSX** agar arah visual proyek terkunci pada satu sumber kebenaran yang dapat diparsing oleh `parseDesignFile()` di [design-measure.mjs](../loopdesign/scripts/design-measure.mjs).

## Aturan Penulisan Wajib

1. **Satu arah estetika konkret:** Hindari kata generik kosong seperti `clean`, `modern`, `sleek`, `minimal`, atau `premium` pada baris `Karakter:`.
2. **Rasa dulu, hex belakangan:** Pilih `Rasa:` terlebih dulu, lalu pilih satu ID palet dari [palettes.json](../loopdesign/references/palettes.json) (atau deklarasikan `"merek sendiri"` jika brand sudah memiliki palet resmi). Rujuk [color-feel.md](../loopdesign/references/color-feel.md) dan [colour.md](../loopdesign/references/colour.md).
3. **Semua warna lewat token & netral tint:** Setiap hex CSS harus tertulis di `DESIGN.md`; netral seperti `--text-muted` dan `--border` diturunkan sebagai `tint #HEX <persen>%`.
4. **Sertakan `Banned Patterns:`:** Tuliskan daftar anti-pola spesifik yang dilarang pada proyek (mis. gradien ungu-cyan, ikon emoji di UI, 3 kartu fitur seragam sejajar, hero boilerplate 2 tombol, glowing orbs).
5. **Kontrak interaksi wajib:** Sertakan blok ```` ```behavior-contract ```` agar probe perilaku deterministik tetap berjalan setiap iterasi.

## Format Baku (`parseDesignFile()` Compatible)

Gunakan persis label berikut pada root workspace (`DESIGN.md`):

````markdown
# DESIGN.md — <Nama Proyek>

Arah: <Nama arah estetika, mis. "Lembar editorial tenang">
Karakter: <2-3 kata konkret, mis. "presisi, lega, hangat">
Dunia: <Material/lingkungan produk, mis. "kertas catatan dan tinta biru">
Momen: <1-2 titik fokus utama yang boleh kaya warna>
Rasa: <Emosi yang ingin dibangun, mis. "lega dan tepercaya">
Palet: white-link-blue — Sheet and biro
- Dominan 60% — #FFFFFF — latar utama (ground)
- Sekunder 30% — #F4F4F4 — surface kartu dan teks sekunder
- Aksen 10% — #1A4BE0 — aksi primer dan satu penanda status
Field: #FFFFFF #F4F4F4
Ruang: <Keputusan area kosong utama dan elemen yang sengaja dikurangi>

Token:
- #FFFFFF — ground utama
- #F4F4F4 — surface kartu
- #111111 — ink utama
- #1A4BE0 — aksen primer

Netral:
- --text-muted: tint #111111 60%
- --border: tint #111111 15%

Tipografi: Satoshi (display), General Sans (body)
Signature: <Satu detail pembeda khas produk>

Banned Patterns:
- Gradien ungu atau biru-cyan generik
- Emoji menggantikan ikon fungsional
- Tiga kartu identik dalam satu baris tanpa fokus
- Hero boilerplate dua tombol tanpa bukti produk
- Efek glowing orbs atau glassmorphism berlebihan

```behavior-contract
{
  "initial": [
    { "id": "main-visible", "label": "heading utama terlihat", "kind": "exists", "selector": "main h1", "expected": true }
  ],
  "actions": []
}
```
````

## Referensi Token & Spacing Awal

- Skala spacing, ramp netral, dan tombol awal: [unslop-tokens.md](../loopdesign/references/unslop-tokens.md)
- Strategi ruang kosong: [space.md](../loopdesign/references/space.md)
