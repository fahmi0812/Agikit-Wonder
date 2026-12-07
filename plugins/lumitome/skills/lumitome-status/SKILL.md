---
name: lumitome-status
description: >-
  Cek status & mode Lumitome yang aktif, ganti alur serial/paralel, atau matikan/nyalakan
  sementara delegasi Lumitome (on/off).
---

# Status & Kontrol Lumitome

Jalankan perintah yang sesuai dengan permintaan user menggunakan `lumi_ctl.py`:

- Cek status saat ini:
  `/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py status`
- Matikan sementara delegasi 4 peran:
  `/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py off`
- Nyalakan kembali delegasi 4 peran:
  `/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py on`
- Ubah alur ke `serial` atau `paralel`:
  `/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py serial`
  `/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py paralel`

Tampilkan hasil status secara ringkas kepada user.
