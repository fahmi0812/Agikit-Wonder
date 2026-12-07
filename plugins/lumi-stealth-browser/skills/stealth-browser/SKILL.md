---
name: stealth-browser
description: Panduan penggunaan CloakBrowser / cloakbrowser-mcp untuk otomatisasi web privat & anti-deteksi bot yang sah serta aturan keamanan CAPTCHA.
---

# Skill: Stealth Browser (`stealth-browser`)

Panduan ini mengatur penggunaan **Lumitome Stealth Browser** (`lumi-stealth-browser`) berbasis `CloakHQ/CloakBrowser` dan `cloakbrowser-mcp`.

## Kapan Memilih Stealth Browser vs Chrome DevTools Plugin?

| Kasus Penggunaan | `lumi-cloakbrowser` (`stealth-browser`) | `chrome-devtools-plugin` (`chrome-devtools`) |
|------------------|---------------------------------------|-------------------------------------------|
| **Tujuan Utama** | Web automation privat, anti-bot bypass yang sah, riset web anti-fingerprinting. | Debugging lokal, inspeksi DOM, audit CSS, network monitoring, performance profiling. |
| **Karakteristik** | Menyamarkan sidik jari browser (fingerprints), menghindari deteksi bot standar. | Browser standar developer dengan kontrol penuh DevTools protocol. |
| **Lingkungan** | Skrip otomatisasi web, scraping riset, pengujian end-to-end dengan proteksi anti-bot. | Pengembangan UI lokal, perbaikan bug layout, audit aksesibilitas (a11y) & LCP. |

---

## Aturan Keamanan Wajib & Etika Bot
1. **Proteksi CAPTCHA & Verifikasi Manusia**: 
   > [!CAUTION]
   > Jika situs web menampilkan CAPTCHA, Cloudflare Interstitial menantang, atau gerbang verifikasi manusia (reCAPTCHA, hCaptcha, Turnstile), agen **WAJIB BERHENTI SEGERA** dan menyerahkan penyelesaiannya langsung kepada pengguna. Dilarang keras mencoba memecahkan, mengotomatisasi, atau mem-bypass CAPTCHA.
2. **Kepatuhan Kunjungan**: Hormati `robots.txt`, batas kecepatan rate limiting, serta ketentuan layanan (ToS) situs target.
3. **Privasi & Data Sensitif**: Jangan pernah merekam kredensial pengguna, token autentikasi rahasia, atau informasi identitas pribadi (PII) ke dalam log publik.

---

## Contoh Penggunaan Cepat Python CloakBrowser

Jika Anda menggunakan pustaka Python `cloakbrowser` secara langsung di skrip otomatisasi:

```python
from cloakbrowser import launch

# Memulai sesi CloakBrowser dengan perlindungan anti-deteksi sidik jari
browser = launch(headless=False)
page = browser.new_page()

page.goto("https://example.com")
print(page.title())

# Lakukan tindakan riset yang sah...
browser.close()
```

Melalui MCP (`cloakbrowser-mcp`), alat ini siap diintegrasikan ke dalam agen AI Antigravity untuk menjalankan tugas otomatisasi web tingkat lanjut secara aman dan transparan.
