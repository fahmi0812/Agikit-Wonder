# Batas Kemampuan Skill, Menghindari Sterilitas, dan Penanda Tulisan Manusia

## Apa yang bisa dan tidak bisa dilakukan skill ini

Skill ini menghasilkan **draf untuk disunting manusia**, bukan teks jadi yang setara
tulisan manusia. Pembedaan ini lahir dari pengukuran. Pada Agustus 2026, satu-satunya
intervensi yang menggerakkan skor detektor secara berarti adalah suntingan tangan penulis
(dari sekitar 1 persen ke 45 persen), sementara semua penyetelan gaya otomatis, dari yang
paling mampat sampai yang paling longgar, mendarat di 1 sampai 2 persen. Pengukuran 26
Oktober 2026 menunjukkan aturan skill juga dapat menggerakkan skor: esai PLTN dengan
fakta yang sama mendapat AI 89 persen tanpa skill dan 32 persen dengan skill. Skor
human-nya (59 persen), begitu pula esai FCEV buatan skill 1.7 tanpa suntingan (68 persen),
tetap di bawah pita tulisan penulis (80 sampai 98 persen). Lihat
`references/changelog-and-detectors.md` (bagian Detektor pihak ketiga).

Karena itu, keluaran skill ini adalah **titik awal** dalam alur kerja. Nilainya ada
pada dua hal yang memang terbukti, yaitu teks yang metrik gayanya berada di pita korpus
penulis sehingga suntingan yang diperlukan lebih sedikit, dan laporan metrik yang
menunjukkan di mana teks masih menyimpang. Langkah terakhir, membaca dan menyunting
dengan tangan, tetap milik penulis, dan tidak ada versi skill ini yang akan
menghapusnya.

Jika teks akan diperiksa detektor, sunting dulu dengan tangan sebelum memindai, dan
baca `references/changelog-and-detectors.md` (bagian Detektor pihak ketiga).

## Menghindari sterilitas

Membuang pola AI baru separuh pekerjaan. Prosa yang bersih tapi tanpa suara sama
kentaranya dengan slop.

Tanda tulisan tanpa suara: semua kalimat sepanjang dan sestruktur sama, tidak ada
penilaian, tidak ada pengakuan ketidakpastian, tidak ada sudut pandang orang pertama
ketika seharusnya ada (hanya pada register semiformal, lihat aturan kata ganti orang pertama
di `references/kaidah-eyd-kbbi.md` (bagian Kaidah yang sering terlewat)), dan terbaca seperti siaran pers.

Namun **terapkan bagian ini hanya jika isi dan suara penulis memang menuntutnya.** Untuk
teks teknis, ensiklopedis, hukum, atau rujukan, netral dan datar justru *adalah* suara
manusia yang benar. Jangan menyuntikkan opini atau orang pertama ke sana.

Cara menambahkan suara pada register yang memang memungkinkan:

- **Akui keterbatasan secara terbuka.** Dalam korpus PRIB ini muncul konsisten sejak
  2011 sampai 2025. Jangan pernah menghaluskan atau menghapus pengakuan keterbatasan.
- **Variasikan ritme.** Kalimat pendek. Lalu kalimat yang lebih panjang dan mengambil
  waktu untuk sampai ke tujuannya.
- **Biarkan sedikit tidak rapi.** Struktur yang sempurna terasa algoritmik.

Ada satu ketegangan yang harus dikelola dengan sadar. Langkah 5c membuang personifikasi
dan diksi santai, sedangkan bagian ini meminta teks tidak steril. Keduanya tidak
bertabrakan asalkan sumber warnanya dipindah, yaitu dari watak benda mati menjadi
keterusterangan penulis. "Model itu menghafal, bukan belajar" diganti, tetapi "Yang
kedua itulah yang kita pedulikan" dan "angka yang Anda laporkan itu bisa jadi hanyalah
keberuntungan inisialisasi" justru dipertahankan.

## Yang tidak boleh ditandai

Penulis manusia yang baik bisa mengenai beberapa pola di katalog tanpa keterlibatan AI
sama sekali. Rincian lengkapnya di bagian F `references/id-ai-tells.md`. Ringkasnya,
jangan menandai:

- Pasif dalam bagian Metode dan Hasil. Itu konvensi disiplin.
- Istilah teknis serapan yang memang baku.
- Kalimat panjang dalam dokumen hukum, akreditasi, dan kurikulum.
- Ejaan rapi dan konsisten. Kerapian bukan bukti AI.
- `seperti yang` sebagai penanda rujukan ke gambar, tabel, atau penelitian terdahulu.
- Register formal itu sendiri.
- Metafora mati yang sudah baku di literatur teknik, misalnya gradien lenyap dan ReLU
  mati.
- Terjemahan harfiah yang memang sedang dikutip sebagai rumusan resmi sebuah lembaga.
  Kutipannya dibiarkan utuh, padanannya diberikan sesudahnya, lalu padanan itulah yang
  dipakai di seluruh dokumen.

Cari **gerombolan** tell, bukan tell tunggal. Satu `namun` tidak berarti apa-apa.

## Tanda tulisan manusia yang harus dipertahankan

Jika menemui hal berikut, condonglah membiarkan prosanya:

- Detail spesifik yang sulit dikarang: angka tak bulat, nama alat, nomor kontrak,
  tanggal persis.
- Perasaan bercampur dan ketegangan yang tidak terselesaikan.
- Pengakuan keterbatasan yang merugikan penulis sendiri.
- Variasi panjang kalimat yang lebar.
- Sisipan, tanda kurung, dan koreksi diri.
- Salah ketik dan penggalan kalimat. Ini bukan gaya yang harus ditiru, tetapi
  keberadaannya adalah bukti kuat bahwa teks itu ditulis manusia. Perbaiki salah
  ketiknya, jangan jadikan alasan menulis ulang seluruh paragraf.
