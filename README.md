<div align="center">

<img src="assets/logo.png" alt="Agikit-Wonder" width="180" />

# Agikit-Wonder

Agikit-Wonder adalah bundel agentic modular mutakhir untuk **Antigravity** (8 plugin native + 5 Mode Lumitome + 3 MCP lintas-platform + 1 MCP Windows (`fastsh`)) dan **Harness AI lainnya** (Claude Code, Cursor, Codex, OpenCode, Gemini CLI) dilengkapi dengan portable BM25 Skill Router.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Plugins](https://img.shields.io/badge/Plugins-8-emerald.svg)](router/CATALOG.md)
[![Skills](https://img.shields.io/badge/Skills-78-purple.svg)](router/CATALOG.md)
[![Antigravity + Universal](https://img.shields.io/badge/Antigravity-Universal-orange.svg)](router/AGENTS-UNIVERSAL.md)

</div>

---

## 1. Install via Prompt di Antigravity (Recommended)

Salin prompt di bawah ini ke chat Antigravity Anda:

```markdown
Tolong klon repositori https://github.com/fahmi0812/Agikit-Wonder.git ke direktori sementara, deteksi OS/shell dan binary Python lokal (`python3`, `python`, atau `py`), lalu jalankan `scripts/install.py --target antigravity --verify`.

Jika terjadi error pada tahap mana pun (kloning, dependensi/biner MCP, path `hooks.json`/`mcp_config.json`, izin akses, atau perbedaan lingkungan Windows/Linux/macOS), diagnosa penyebabnya dan perbaiki secara mandiri serta sesuaikan dengan sistem saya sampai seluruh proses berhasil tanpa error (hanya bertanya ke saya jika butuh izin/kredensial sistem).

Setelah instalasi selesai, verifikasi seluruh 8 plugin & server MCP (`lumitome-codemem`, `lumitome-fastsh` pada Windows, `lumi-rust-blender`, `lumi-cloakbrowser`) via `GetAllPlugins`, pastikan `lumi_ctl.py --self-test` mengembalikan `SELF_TEST_OK` dan `router/skill_router.py --self-test` mengembalikan `SKILL_ROUTER_OK` sehingga semuanya terpasang sempurna. Laporkan ringkasan status terpasang beserta penyesuaian lokal yang dilakukan (jika ada), lalu tampilkan kartu Marketplace resmi Google untuk memasang:
- Modern Web Guidance (`antigravity-plugins-official/plugin/modern-web-guidance-plugin`)
- Elephant-Goldfish Model (EGM) (`antigravity-plugins-official/plugin/egm`)
```

### Update via Prompt di Antigravity (Bagi yang Sudah Pernah Install)

Jika Anda sudah pernah memasang Agikit-Wonder sebelumnya, salin prompt berikut ke chat Antigravity untuk memperbarui ke versi terbaru dan menyesuaikan dengan lingkungan Antigravity Anda:

```markdown
Tolong perbarui instalasi Agikit-Wonder saya ke versi terbaru dari https://github.com/fahmi0812/Agikit-Wonder.git. Jika folder repositori lokal Agikit-Wonder sudah ada dan bersih, jalankan `git pull --ff-only`; jika belum ada atau terjadi konflik lokal, klon bersih ke direktori sementara.

Deteksi OS/shell (Windows/Linux/macOS), binary Python lokal (`python3`, `python`, atau `py`), serta lingkungan Antigravity saat ini (`~/.gemini/config/plugins/`), lalu jalankan `scripts/install.py --target antigravity --verify` untuk menyinkronkan seluruh 8 plugin, hook, `AGENTS.md`, dan `mcp_config.json` tanpa mengganggu plugin pihak ketiga/Marketplace lain yang sudah terpasang.

Jika terjadi error pada tahap mana pun (`git pull`/konflik, perbedaan versi atau struktur Antigravity, path `hooks.json`/`mcp_config.json`, dependensi/biner MCP, izin akses, cache lama, atau kegagalan verifikasi), diagnosa akar masalahnya dan perbaiki secara mandiri serta sesuaikan dengan lingkungan sistem saya sampai seluruh proses update & verifikasi berhasil 100% tanpa error (hanya bertanya ke saya jika benar-benar butuh izin/kredensial sistem atau keputusan yang tidak bisa dibatalkan).

Setelah pembaruan selesai, lakukan verifikasi akhir:
- Pastikan `~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py --self-test` mengembalikan `SELF_TEST_OK`
- Pastikan `router/skill_router.py --self-test` mengembalikan `SKILL_ROUTER_OK`
- Cek global rules budget (`<= 24 KB`)
- Pastikan output `Dr. Eggbot validator: PASS (8 plugins, ...)`

Terakhir, laporkan ringkasan perubahan yang ter-update, penyesuaian lokal yang dilakukan (jika ada), serta status mode Lumitome yang aktif.
```

---

## 2. Install via Prompt di Harness Lain (Claude Code, Cursor, Codex, OpenCode, Gemini CLI)

Salin prompt di bawah ini ke AI harness Anda:

```markdown
Tolong klon repositori https://github.com/fahmi0812/Agikit-Wonder.git ke direktori sementara, deteksi OS/shell dan binary Python lokal (`python3`, `python`, atau `py`), lalu jalankan `scripts/install.py --target claude` (sesuaikan `--target` dengan harness yang sedang digunakan: `cursor`, `codex`, `opencode`, atau `generic`).

Jika terjadi error karena perbedaan sistem (Windows/Linux/macOS, path, permission, atau dependensi), diagnosa dan perbaiki secara mandiri serta sesuaikan dengan lingkungan saya sampai terpasang sempurna tanpa error. Setelah selesai, tautkan panduan `AGENTS-UNIVERSAL.md`, pastikan `router/skill_router.py --self-test` mengembalikan `SKILL_ROUTER_OK`, dan gunakan `router/skill_router.py "<ringkasan tugas>" --top 5` agar hanya memuat maksimal 5 skill relevan per tugas untuk efisiensi konteks.
```

---

## 3. Install Manual via Terminal (Lintas-Platform Windows, Linux, & macOS)

Jalankan perintah berikut di terminal Anda:

- **Linux / macOS:**
  ```bash
  git clone https://github.com/fahmi0812/Agikit-Wonder.git
  cd Agikit-Wonder
  ./install.sh --target antigravity   # Atau pilih: claude, cursor, codex, opencode, generic
  ```

- **Windows PowerShell:**
  ```powershell
  git clone https://github.com/fahmi0812/Agikit-Wonder.git
  cd Agikit-Wonder
  .\install.ps1 --target antigravity   # Atau: python scripts/install.py --target antigravity
  ```

---

## 4. Daftar 8 Plugin Modular

| Nama Plugin | Jumlah Skill | MCP Terkait | Fokus Domain |
| :--- | :---: | :--- | :--- |
| **agikit-loopdesign** | 10 | - | Desain UI iteratif, design tokens, dan taste-skill anti-slop |
| **lumi-cad-sipil** | 7 | - | CAD parametrik, build123d, DXF, dan DFM manufaktur |
| **lumi-fullstack-rust** | 8 | `lumitome-codemem` | Arsitektur Rust, fast-anything, OWASP security & stack diagram |
| **lumi-gamedev-godot** | 27 | - | Godot 4.7 gamedev (2D/3D, shader, AI, network & testing) |
| **lumi-motion-3d** | 10 | `lumi-motion-3d_lumi-rust-blender` | Blender 3D, GSAP, Remotion video & motionmaxxing |
| **lumi-office-kuliah** | 9 | - | Akademik Indonesia (EYD V, tesis), presentasi & dokumen |
| **lumi-stealth-browser** | 1 | `lumi-stealth-browser_lumi-cloakbrowser` | Penjelajahan privat anti-deteksi dan manajemen cookie |
| **lumitome** | 6 | `lumitome_lumitome-codemem`, `lumitome_lumitome-fastsh` (Windows) | Orkestrasi multi-agen 4 peran dengan 5 mode eksekusi |

Lihat daftar skill selengkapnya di [router/CATALOG.md](router/CATALOG.md).

---

## 5. 5 Mode Lumitome

Lumitome menyediakan 5 mode eksekusi multi-agen serial/paralel untuk kontrol kualitas dan kecepatan kerja agen:

| Mode | Thinking | Search | Builder | Reviewer | Karakteristik & Rigor |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Lumitome Low** (`/lumitome-low`) | Neon | Hydrogen | Hydrogen | Neon | Fast-path cepat (1-2 file), 1x review cepat. |
| **Lumitome Normal** (`/lumitome-normal`) | Neon | Hydrogen | Neon | Neon | Standar default, Builder kelas Neon (`flash`) wajib jalankan test nyata, 1x review menyeluruh. |
| **Lumitome Medium** (`/lumitome-medium`) | Neon | Hydrogen | Neon | Carbon | Perencanaan bertahap, edge cases, review Carbon. |
| **Lumitome High** (`/lumitome-high`) | Carbon | Hydrogen | Neon | Carbon | Arsitektur ketat, Repro-Before-Edit, Review Carbon 2 sumbu paralel. |
| **Lumitome Ultra** (`/lumitome-ultra`) | Carbon | Hydrogen | Neon | Carbon | Deep pre-mortem, full test/lint, Review Carbon 2 sumbu + Adversarial Audit. |

Gunakan `/lumitome-status` untuk memeriksa atau mengganti mode yang sedang aktif.

---

## 6. Keamanan, Privasi & Lisensi

- **Zero Kredensial & Telemetri:** Repositori ini bersih dari file `.env`, kunci privat SSH, token API, dan telemetri tersembunyi.
- **Safety Guard Bawaan:** Pemblokiran otomatis terhadap penggunaan `sudo`, penghapusan root/home, serta akses langsung ke file sensitif.
- **Kebijakan CAPTCHA:** Penggunaan ekstensi penjelajahan privat (`CloakBrowser`) diwajibkan untuk berhenti total pada tantangan CAPTCHA / anti-bot manusia.
- **Lisensi:** Didistribusikan di bawah [Lisensi MIT](LICENSE). Lihat juga catatan [NOTICE.md](NOTICE.md).
