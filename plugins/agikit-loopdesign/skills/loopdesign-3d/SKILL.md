---
name: loopdesign-3d
description: "Siklus review dan penyempurnaan scene Three.js / React Three Fiber / drei / postprocessing terhadap referensi kamera 3D (maks 8 ronde) menggunakan design-snapshot.mjs dan sub-agen agikit-design-critic, lalu menyimpan section yang lolos ke .agikit/library/."
license: MIT
---

# Loopdesign 3D: Siklus Review Scene Three.js

Gunakan skill ini ketika membangun objek, globe, produk interaktif, atau adegan 3D berbasis `three`, `@react-three/fiber`, `@react-three/drei`, dan `@react-three/postprocessing` yang harus menyamai kualitas visual referensi serta berjalan lancar di perangkat mobile.

## Alur Kerja Wajib

1. **Cek `.agikit/library/` lebih dulu:**
   - Periksa apakah komponen atau scene 3D (`"kind": "3d"`) sudah pernah lolos dan tersimpan di `.agikit/library/`. Pakai ulang bila relevan.
2. **Kunci Referensi & Kontrak (`DESIGN.md`):**
   - Catat referensi visual 3D (gambar, frame video, atau URL), target sudut kamera (FOV, posisi kamera, titik target), palet pencahayaan, dan batasan performa di `DESIGN.md` (lihat [design-md](../design-md/SKILL.md)).
3. **Bangun & Render dari Sudut Kamera Referensi:**
   - Implementasikan scene dengan `@react-three/fiber`, `@react-three/drei`, dan `@react-three/postprocessing` (jaga kesederhanaan geometry, material PBR, dan draw calls).
   - Tangkap render desktop dan sudut referensi dengan [design-snapshot.mjs](../loopdesign/scripts/design-snapshot.mjs):
     ```bash
     node ../loopdesign/scripts/design-snapshot.mjs <url-atau-file.html> <workspace>/.tmp/loopdesign/scene-3d.html --width 1440 --height 810
     ```
   - Verifikasi juga viewport mobile (`--width 390 --height 844`) atau gunakan `chrome-devtools-plugin` untuk memastikan kanvas WebGL merespons mulus tanpa lag atau pemotongan viewport.
4. **Kritik Side-by-Side oleh `agikit-design-critic`:**
   - Panggil sub-agen `agikit-design-critic` lewat `invoke_subagent` (Mode 3D Scene) dengan gambar referensi dan hasil render side-by-side.
   - Kritikus menilai skor `1–10` pada 5 dimensi 3D:
     - `shape`: ketepatan siluet dan proporsi geometri.
     - `materials`: akurasi roughness, metalness, tekstur, dan shader.
     - `lighting`: arah cahaya, kontras bayangan, dan env-map.
     - `scale`: rasio ukuran antar-elemen dan framing kamera.
     - `motion`: kehalusan animasi, orbit/scroll response, serta stabilitas mobile.
5. **Iterasi & Simpan (Maks 8 Ronde):**
   - Perbaiki dimensi berskor terendah terlebih dulu lalu render ulang (maksimum 8 ronde).
   - Apabila seluruh 5 skor 3D mencapai `>= 8`, `0` pola AI-slop tersisa, dan uji mobile berjalan lancar, simpan section ke `.agikit/library/<section>/`:
     - `code/` — komponen Three.js/R3F dan shader terkait.
     - `style.md` — parameter kamera, pencahayaan, material, dan token warna.
     - `screenshot.jpg` — render utama hasil akhir.
     - `meta.json`:
       ```json
       {
         "name": "<section-slug>",
         "kind": "3d",
         "createdAt": "<ISO-8601>",
         "scores": { "shape": 8, "materials": 8, "lighting": 8, "scale": 8, "motion": 8 },
         "source": "<relative-path-or-url>"
       }
       ```
   - Jika melewati 8 ronde tanpa mencapai `>= 8` di semua dimensi, hentikan (`HALT`), jangan simpan ke `.agikit/library/`, dan laporkan dimensi yang masih belum cocok agar pengguna meninjau.

## Catatan Lingkungan Headless

- Jika WebGL headless pada Chrome CDP gagal merender shader tertentu, dokumentasikan temuan tersebut dan arahkan pemeriksaan interaktif ke `chrome-devtools-plugin` pada browser desktop/mobile nyata.
