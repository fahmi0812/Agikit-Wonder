# Audit Berkas yang Sudah Disunting Model Lain

## Menerima berkas yang sudah disunting model lain

Alur ini dipakai ketika penulis menjalankan model lain lebih dahulu, misalnya Gemini,
lalu membawa hasilnya untuk diperiksa. Pekerjaannya **bukan menulis ulang**, melainkan
memisahkan perbaikan bahasa yang memang lebih baik dari kerusakan yang terbawa serta.

**Jangan pernah menerima berkas semacam itu hanya karena metriknya lulus.** Pada dua
kasus nyata, versi model lain lulus sembilan dari sembilan baris berambang sekaligus
menghapus satu paragraf penuh, sembilan rujukan persamaan, sembilan rujukan program,
lima sitasi, dan belasan angka terverifikasi. Pada uji 18 November 2026, suntingan Gemini
juga menghapus seluruh AI pattern GPTZero, tetapi skor AI-nya naik dari 72 ke 88 persen,
sehingga nol AI pattern pun bukan alasan untuk menerima berkas.

### Urutan kerja

1. Minta atau cari **berkas versi lama**. Tanpa pembanding, audit ini mustahil.
2. Arsipkan berkas mentah model lain sebelum menyunting apa pun.
3. Jalankan sebelas pemeriksaan di bawah, seluruhnya dengan skrip pembanding.
4. Laporkan temuan sebagai tabel sebelum dan sesudah, lalu **tanyakan keputusan yang
   memang wewenang penulis**, yaitu istilah baru, judul bagian, dan format persamaan.
5. Sunting lewat skrip berpasangan (lama, baru) dengan `assert` supaya tiap potongan
   dipastikan ketemu, bukan dengan menulis ulang berkasnya.

### Sebelas pemeriksaan wajib

1. **Blok kode.** Ekstrak seluruh blok berpagar lalu bandingkan persis. Satu spasi
   indentasi yang bergeser sudah membuat berkas tidak lagi sama dengan repositori kode.
2. **Angka.** Normalkan dulu penulisan desimal, misalnya `0{,}5` menjadi `0,5`, lalu
   bandingkan himpunan angkanya. Angka yang hilang hampir selalu berarti kalimat yang
   memuatnya ikut terhapus.
3. **Rujukan silang.** Hitung `Persamaan \(\d+\.\d+\)`, `Program \d+\.\d+`,
   `Tabel \d+\.\d+`, `Gambar \d+\.\d+`, dan tiap sitasi tahun. Jumlahnya harus sama atau
   lebih. Ini pemeriksaan yang paling sering menyelamatkan dokumen teknis.
4. **Cacah paragraf per bagian.** Kalau satu bagian menyusut satu paragraf, cari paragraf
   mana yang hilang. Jangan hanya membandingkan cacah kata.
5. **Kalimat bersitasi.** Baca ulang tiap kalimat yang membawa nama penulis dan tahun
   terhadap naskah lama. Model lain kerap meringkas temuan pustaka sampai maknanya
   bergeser, dan yang terbuang sering justru bagian yang menyambung ke tabel sendiri.
6. **Istilah baru.** Grep tiap istilah yang tidak ada di versi lama ke seluruh folder
   dokumen bersaudara. Istilah yang hanya hidup di satu bab akan memecah keseragaman.
7. **Judul bagian.** Judul yang berubah akan merembet ke daftar isi, kunci jawaban, dan
   slide. Ini keputusan penulis, jadi tanyakan, jangan putuskan sendiri.
8. **Persamaan terpampang.** Hitung blok `$$` dan `\begin{equation}`. Model lain gemar
   memecah hitungan sebaris menjadi blok terpampang, dan itu mengubah cacah halaman.
   Kalau dokumen aslinya tidak memakai pola itu, kembalikan. Kalau sudah memakai,
   tanyakan apakah tambahannya dipertahankan.
9. **Tanda persen dan satuan.** Model lain gemar mengganti kata *persen* menjadi `%`.
   Ikuti kebiasaan dokumen, dan hati-hati karena penggantian dengan regex akan ikut
   memakan atribut gambar seperti `{width=85%}`.
10. **Struktur daftar.** Periksa baris kosong sebelum daftar bernomor dan sub-butir
    (a)(b)(c) yang dipisah menjadi paragraf lepas. Keduanya memutus penomoran di pandoc.
11. **Kepadatan kata pemadat.** Bandingkan frekuensi tiap kata pemadat versi lama lawan
    versi baru, bukan hanya angka gabungannya. Yang paling banyak hilang biasanya kata
    *itu*, dan itulah yang paling dulu dikembalikan.

### Yang biasanya memang lebih baik dan harus dipertahankan

Jangan mengembalikan versi lama hanya karena berbeda. Perbaikan yang biasanya nyata dan
layak dipertahankan adalah personifikasi yang hilang, frasa kolokial yang naik register,
pembuka kalimat monoton yang lenyap, rerata panjang kalimat yang naik ke pita 16 sampai
21, dan padanan istilah asing yang menjadi lebih konsisten.
