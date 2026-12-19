<div align="center">

<img src="assets/logo.png" alt="Agikit-Wonder" width="180" />

# Agikit-Wonder

**Agikit-Wonder v2.8** adalah bundel agentic modular untuk **Antigravity App v2.42.0+ / CLI v1.5.30+ / IDE v2.10.0+** (8 plugin native, 78 skill tanpa pemotongan `<= 24,000 B`, 5 Mode Lumitome Helium+Neon+Carbon dengan Fail-Closed Runtime Witness & Verdict Gate, 17-tool `lumitome_lumitome-codemem` default-ON via `os.execv`, Multi-Account Profile Sync otomatis `~/.antigravity-accounts/profiles/*` via hardlink biner MCP, dan dukungan Multi-Root Workspace) serta **Harness AI lainnya** (Claude Code, Cursor, Codex, OpenCode, Gemini CLI) dengan portable BM25 Skill Router.

[![Version](https://img.shields.io/badge/Version-v2.8-0ea5e9.svg)](README.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Plugins](https://img.shields.io/badge/Plugins-8-emerald.svg)](router/CATALOG.md)
[![Skills](https://img.shields.io/badge/Skills-78-purple.svg)](router/CATALOG.md)
[![Self-Tests](https://img.shields.io/badge/Self--Tests-38%2F38-brightgreen.svg)](plugins/lumitome/scripts/self_test.py)
[![Antigravity + Universal](https://img.shields.io/badge/Antigravity-Universal-orange.svg)](router/AGENTS-UNIVERSAL.md)

</div>

---

## 1. Install via Prompt di Antigravity (Recommended)

Salin prompt di bawah ini ke chat Antigravity Anda:

```markdown
Tolong klon repositori https://github.com/fahmi0812/Agikit-Wonder.git ke direktori sementara, deteksi OS/shell (Windows/Linux/macOS), binary Python 3 lokal (`python3`, `python`, atau `py -3`), serta layout instalasi Antigravity (`~/.gemini/config/plugins/` termasuk symlink bersama dan multi-profil `~/.antigravity-accounts/profiles/*`), lalu jalankan `scripts/install.py --target antigravity --verify`.

Installer v2.8 akan otomatis mengunduh (dengan timeout 30 detik) & memverifikasi SHA-256 biner `codebase-memory-mcp` `v0.13.0`, `rust-blender-mcp` `v0.5.7` + `bmcp_bridge`, serta `fastsh` `v1.5.0` khusus Windows; menghapus entri `lumitome-fastsh` pada Linux/macOS agar bebas proses idle; mem-backup `mcp_config.json` rusak sebelum penulisan ulang; dan menyinkronkan seluruh profil akun via hardlink hemat disk (tambahkan `--no-sync-profiles` bila ingin membatasi ke 1 profil).

Jika terjadi error pada tahap mana pun (kloning, unduhan/ekstraksi biner MCP, perbedaan versi atau struktur Antigravity/symlink multi-profil, path `hooks.json`/`mcp_config.json`, izin akses, atau perbedaan lingkungan Windows/Linux/macOS), diagnosa akar masalahnya dan perbaiki secara mandiri serta sesuaikan dengan sistem saya sampai seluruh proses instalasi & verifikasi berhasil 100% tanpa error (hanya bertanya ke saya jika benar-benar butuh izin/kredensial sistem).

Setelah instalasi selesai, verifikasi checklist berikut:
- `~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py --self-test` mengembalikan `SELF_TEST_OK` (`38/38` test)
- `router/skill_router.py --self-test` mengembalikan `SKILL_ROUTER_OK` (`78` skill lintas 8 plugin)
- Global rules budget `<= 24,000 bytes`, seluruh `SKILL.md <= 24,000 bytes` (0 terpotong), dan `Dr. Eggbot validator: PASS (8 plugins, 78 skills)` di seluruh profil tersinkron
- Kesiapan server MCP (`lumitome_lumitome-codemem` `v0.13.0` default-ON dengan 17 tool, `lumi-motion-3d_lumi-rust-blender` `v0.5.7`, `lumi-stealth-browser_lumi-cloakbrowser`, serta `lumitome_lumitome-fastsh` `v1.5.0` di Windows)

Laporkan ringkasan status terpasang beserta penyesuaian lokal (jika ada) dan ingatkan saya untuk me-reload window atau membuka percakapan baru agar server MCP termuat (serta menyetujui dialog satu kali **Needs review** untuk local shell hooks pada Antigravity v2.42.0+). Setelah itu, gunakan `search_marketplace` untuk menampilkan kartu Marketplace resmi Google (bila belum terpasang):
- Modern Web Guidance (`antigravity-plugins-official/plugin/modern-web-guidance-plugin`)
- Elephant-Goldfish Model (EGM) (`antigravity-plugins-official/plugin/egm`)
```

### Update via Prompt di Antigravity (Bagi yang Sudah Pernah Install)

Jika Anda sudah pernah memasang Agikit-Wonder sebelumnya, salin prompt berikut ke chat Antigravity untuk memperbarui ke versi terbaru dan menyesuaikan dengan lingkungan Antigravity Anda:

```markdown
Tolong perbarui instalasi Agikit-Wonder saya ke versi terbaru dari https://github.com/fahmi0812/Agikit-Wonder.git. Jika folder repositori lokal Agikit-Wonder sudah ada dan bersih, jalankan `git pull --ff-only`; jika belum ada atau terjadi konflik lokal, klon bersih ke direktori sementara.

Deteksi OS/shell (Windows/Linux/macOS), binary Python 3 lokal (`python3`, `python`, atau `py -3`), serta layout `~/.gemini/config/plugins/` (termasuk symlink shared config) dan seluruh profil `~/.antigravity-accounts/profiles/*`, lalu jalankan `scripts/install.py --target antigravity --verify` untuk:
- Melakukan hot-upgrade atomik bebas `ETXTBSY`/file-lock ke biner MCP terverifikasi SHA-256 (`codebase-memory-mcp` `v0.13.0`, `rust-blender-mcp` `v0.5.7` + `bmcp_bridge`, Windows `fastsh` `v1.5.0`)
- Memigrasikan `hooks.json` lama ber-UUID ke path relatif `./hooks/lumi_hook.py`
- Membersihkan path usang atau entri `lumitome-fastsh` idle di Linux/macOS
- Mendeduplikasi biner via hardlink lintas seluruh profil akun tanpa mengganggu plugin pihak ketiga/Marketplace lain yang sudah terpasang

Jika terjadi error pada tahap mana pun (`git pull`/konflik, perbedaan versi atau struktur Antigravity, path `hooks.json`/`mcp_config.json`, dependensi/biner MCP, izin akses, cache lama, atau kegagalan verifikasi), diagnosa akar masalahnya dan perbaiki secara mandiri serta sesuaikan dengan lingkungan sistem saya sampai seluruh proses update & verifikasi berhasil 100% tanpa error (hanya bertanya ke saya jika benar-benar butuh izin/kredensial sistem atau keputusan yang tidak bisa dibatalkan).

Setelah pembaruan selesai, lakukan verifikasi akhir:
- Pastikan `~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py --self-test` mengembalikan `SELF_TEST_OK` (`38/38` test)
- Pastikan `router/skill_router.py --self-test` mengembalikan `SKILL_ROUTER_OK` (`78` skill lintas 8 plugin)
- Cek global rules budget (`<= 24,000 bytes`) dan batas preload `SKILL.md <= 24,000 bytes`
- Pastikan output `Dr. Eggbot validator: PASS (8 plugins, 78 skills)` di seluruh profil (untuk pemeriksaan cepat read-only tanpa mutasi disk, jalankan `scripts/install.py --target antigravity --verify-only`)
- Pastikan `mcp_config.json` menunjuk ke biner MCP valid tanpa UUID profil yatim

Terakhir, ingatkan saya untuk me-reload window atau membuka chat baru agar biner MCP yang diperbarui aktif (serta konfirmasi dialog satu kali **Needs review** untuk local shell hooks pada Antigravity v2.42.0+), lalu laporkan ringkasan perubahan yang ter-update, penyesuaian lokal (jika ada), serta status mode Lumitome aktif.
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
  ./install.sh --target antigravity --verify   # Atau pilih: claude, cursor, codex, opencode, generic
  ```

- **Windows PowerShell:**
  ```powershell
  git clone https://github.com/fahmi0812/Agikit-Wonder.git
  cd Agikit-Wonder
  .\install.ps1 --target antigravity --verify   # Atau: python scripts/install.py --target antigravity --verify
  ```

Opsi tambahan untuk `scripts/install.py`: `--verify-only` (verifikasi cepat read-only tanpa mutasi disk khusus `--target antigravity`), `--no-sync-profiles` (batasi instalasi Antigravity ke 1 profil `--home`), dan `--plugins <nama1,nama2>` (pilih plugin tertentu).

> **Catatan UX Antigravity App v2.42.0+:**
> - **Needs review (Local Shell Hooks):** Setelah memasang atau memperbarui plugin `lumitome`, Antigravity v2.42.0+ dapat menampilkan dialog konfirmasi satu kali **Needs review** karena `lumitome` menjalankan local shell hooks (`./hooks/lumi_hook.py`). Setujui sekali untuk mengaktifkan proteksi Layer A/B, Witness, dan Stop Gate.
> - **Show tool arguments (MCP Confirmation):** Pada dialog konfirmasi pemanggilan tool MCP (seperti `lumitome_lumitome-codemem` atau `lumi-motion-3d_lumi-rust-blender`), Anda dapat memperluas **Show tool arguments** untuk meninjau parameter secara transparan sebelum menyetujui eksekusi.

---

## 4. Daftar 8 Plugin Modular

| Nama Plugin | Jumlah Skill | MCP Terkait | Fokus Domain |
| :--- | :---: | :--- | :--- |
| **agikit-loopdesign** | 10 | - | Desain UI iteratif, design tokens, dan taste-skill anti-slop |
| **lumi-cad-sipil** | 7 | - | CAD parametrik, build123d, DXF, dan DFM manufaktur |
| **lumi-fullstack-rust** | 8 | - | Arsitektur Rust, fast-anything, OWASP security & stack diagram |
| **lumi-gamedev-godot** | 27 | - | Godot 4.7 gamedev (2D/3D, shader, AI, network & testing) |
| **lumi-motion-3d** | 10 | `lumi-motion-3d_lumi-rust-blender` | Blender 3D, GSAP, Remotion video & motionmaxxing |
| **lumi-office-kuliah** | 9 | - | Akademik Indonesia (EYD V, tesis), presentasi & dokumen |
| **lumi-stealth-browser** | 1 | `lumi-stealth-browser_lumi-cloakbrowser` | Penjelajahan privat anti-deteksi dan manajemen cookie |
| **lumitome** | 6 | `lumitome_lumitome-codemem`, `lumitome_lumitome-fastsh` (Windows) | Orkestrasi multi-agen 4 peran dengan 5 mode eksekusi |

Lihat daftar skill selengkapnya di [router/CATALOG.md](router/CATALOG.md).

---

## 5. 5 Mode Lumitome

Lumitome menyediakan 5 mode eksekusi multi-agen serial/paralel (matriks model eksplisit **v2.7: Gemini Helium + Neon + Carbon**) untuk kontrol kualitas dan kecepatan kerja agen:

| Mode | Thinking | Search | Builder | Reviewer | Design Critic | Karakteristik & Rigor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Lumitome Low** (`/lumitome-low`) | `Gemini Helium (High)` | `Gemini Helium (Low)` | `Gemini Helium (Medium)` | `Gemini Neon (Medium)` | `Gemini Neon (Medium)` | Fast-path cepat (1-2 file), 1x review cepat. |
| **Lumitome Normal** (`/lumitome-normal`) | `Gemini Neon (Medium)` | `Gemini Helium (Medium)` | `Gemini Helium (High)` | `Gemini Neon (High)` | `Gemini Neon (High)` | Standar default, Builder wajib jalankan test nyata (`FACT`), 1x review menyeluruh. |
| **Lumitome Medium** (`/lumitome-medium`) | `Gemini Neon (High)` | `Gemini Helium (Medium)` | `Gemini Neon (High)` | `Gemini Neon (XHigh)` | `Gemini Neon (High)` | Perencanaan bertahap, edge cases, 1x review `Gemini Neon (XHigh)`. |
| **Lumitome High** (`/lumitome-high`) | `Gemini Carbon (Medium)` | `Gemini Helium (Medium)` | `Gemini Neon (High)` | `Gemini Neon (High)` [Spec] \|\| `Gemini Carbon (Medium)` [Standards] | `Gemini Carbon (Medium)` | Arsitektur ketat, Repro-Before-Edit, Review 2 sumbu paralel (split per axis). |
| **Lumitome Ultra** (`/lumitome-ultra`) | `Gemini Carbon (High)` | `Gemini Helium (Medium)` | `Gemini Neon (XHigh)` | `Gemini Carbon (High)` | `Gemini Carbon (High)` | Deep pre-mortem, full test/lint, Review Carbon 2 sumbu + Adversarial Audit. |

> **Catatan v2.7:** `agikit-design-critic` otomatis mengikuti kelas Reviewer per mode, `Ultra` Builder dikunci eksplisit di `Gemini Neon (XHigh)` (anti-downgrade), dan fallback Antigravity lama memakai `Helium->flash_lite, Neon->flash, Carbon->pro`. Gunakan `/lumitome-status` untuk memeriksa atau mengganti mode yang sedang aktif.

---

## 6. Sorotan Arsitektur & Performa v2.8 (Antigravity App v2.42.0+)

1. **`lumitome_lumitome-codemem` Default-ON (17 Tool) & POSIX `os.execv`:** `codemem_shim.py` kini aktif otomatis kapan pun biner `codebase-memory-mcp` terpasang (nonaktifkan kapan saja lewat `LUMI_CODEMEM=0`), menggantikan proses wrapper Python secara in-place lewat `os.execv` di Linux/macOS (bebas wrapper Python residen & risiko orphan process) serta membatasi ukuran `codemem.err` di `1 MiB`.
2. **Nol Pemotongan Skill (`<= 24,000 B`) via Progressive Disclosure:** Keempat skill besar (`humanizer-id`, `humanizer-en`, `taste-skill`, `emil-design-eng`) dipecah secara verbatim ke sibling `references/*.md` sehingga seluruh 78 `SKILL.md` aman di bawah batas preload `24,000 B` Antigravity v2.42.0+ tanpa kehilangan satu pun aturan, sambil menjaga `hooks: Stop` `taste-skill` utuh untuk Claude Code.
3. **Single-File Lazy `lumi_hook.py` Fast-Paths:** Jalur cepat zero-I/O pada `PreInvocation` tengah-turn, `Stop` non-idle, dan `PostToolUse` non-kode/error langsung keluar sebelum mengimpor `lumi_ctl`, dipadukan dengan pembaca balik biner 64 KB pada `Stop` dan pemisahan `self_test.py` (`38/38` test).
4. **Eggbot v2.8, `--verify-only` Read-Only, & Pre-Wipe Corrupt Backup:** `scripts/install.py` mendukung `--verify-only` (verifikasi cepat bebas tulis disk dengan deduplikasi symlink profil), menegakkan batas `24,000 B` / `name <= 64` / `description <= 1,024` / validasi tautan `references/*.md` + estimasi token metadata, mem-backup `mcp_config.json` rusak sebelum overwrite, serta memakai timeout 30 detik pada unduhan biner.
5. **Matriks Model Eksplisit (`Gemini Helium + Neon + Carbon`) & Fail-Closed Gates:** Pemetaan effort eksplisit untuk seluruh 5 peran (termasuk `agikit-design-critic`), split 2-sumbu Reviewer otomatis pada mode `High` via `infer_reviewer_axis`, isolasi witness `ATTESTED`/`STALE`/`FAILED` per root pada Multi-Root Workspace, serta `review-packet` bebas lock (`git --no-optional-locks`).
6. **Multi-Account Hardlink Sync & Negation-Aware BM25 Skill Router:** Sinkronisasi otomatis seluruh profil `~/.antigravity-accounts/profiles/*` via hardlink, ekstraksi anti-ZipSlip/TarSlip, hot-upgrade atomik bebas `ETXTBSY`, serta `router/skill_router.py` yang mengabaikan ekor negasi (`not for ...`, `bukan untuk ...`) saat mengindeks 78 skill lintas 8 plugin.

---

## 7. Keamanan, Privasi & Lisensi

- **Zero Kredensial & Telemetri:** Repositori ini bersih dari file `.env`, kunci privat SSH, token API, dan telemetri tersembunyi.
- **Safety, Daemon & TCB Guard (Layer A):** Pemblokiran otomatis terhadap `sudo`, `rm -rf /|~|$HOME`, akses file kredensial sensitif, modifikasi `.git/hooks` & `.git/config` (case-insensitive), serta perintah daemon/watcher latar belakang tak terbatas untuk mencegah pembengkakan log SSD TBW.
- **Pinned SHA-256 & Anti-ZipSlip/TarSlip:** Seluruh unduhan biner MCP diverifikasi checksum SHA-256 sebelum ekstraksi tervalidasi terhadap path traversal, symlink, dan batas ukuran dekompresi.
- **Kebijakan CAPTCHA:** Penggunaan ekstensi penjelajahan privat (`CloakBrowser`) diwajibkan untuk berhenti total pada tantangan CAPTCHA / anti-bot manusia.
- **Lisensi:** Didistribusikan di bawah [Lisensi MIT](LICENSE). Lihat juga catatan [NOTICE.md](NOTICE.md).
