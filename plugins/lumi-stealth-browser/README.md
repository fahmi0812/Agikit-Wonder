# Lumitome Stealth Browser (`lumi-stealth-browser`)

Plugin global Antigravity yang menyediakan kemampuan otomatisasi web berbasis privasi dan anti-deteksi bot menggunakan **CloakBrowser** (`CloakHQ/CloakBrowser` & `cloakbrowser-mcp`).

## Fitur Utama
1. **Pemisahan Konteks**: Berjalan terpisah dari `chrome-devtools-plugin` sehingga dapat diaktifkan (`ON`) atau dimatikan (`OFF`) secara mandiri per kebutuhan.
2. **Cloak MCP Shim (`cloak_mcp_shim.py`)**: Menjalankan server MCP `cloakbrowser-mcp` melalui `npx` dengan mekanisme *fallback* otomatis (menjawab JSON-RPC `initialize`, `ping`, `tools/list` dengan aman) agar startup Antigravity tidak pernah mengalami *hang* atau *error*.
3. **Skill `stealth-browser`**: Panduan pemilihan alat antara Stealth Browser dan DevTools standar, lengkap dengan aturan keamanan ketat terhadap proteksi CAPTCHA.

## Struktur Direktori
```text
lumi-stealth-browser/
├── plugin.json
├── mcp_config.json
├── README.md
├── assets/
│   └── logo.svg
├── scripts/
│   └── cloak_mcp_shim.py
└── skills/
    └── stealth-browser/
        └── SKILL.md
```

## Lisensi & Kepatuhan
Dirancang sesuai standar operasional Lumitome untuk riset web yang sah, menghargai batas kecepatan situs, serta mematuhi protokol anti-bypass CAPTCHA.
