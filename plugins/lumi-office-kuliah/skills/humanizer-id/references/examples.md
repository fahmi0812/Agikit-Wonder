# Contoh Penyuntingan Penuh (1–3) dan Rujukan

## Contoh penuh

**Masukan:**

> Dalam era perkembangan teknologi nuklir yang semakin pesat, baterai nuklir merupakan
> salah satu inovasi yang memegang peranan penting. Teknologi ini melakukan pemanfaatan
> terhadap proses peluruhan bahan radioaktif, yang mana hal ini memberikan pengaruh
> terhadap dihasilkannya arus listrik searah. Berbagai keunggulan seperti efisiensi,
> keandalan, dan umur pakai yang panjang menjadikannya solusi yang menjanjikan untuk
> masa depan energi.

**Metrik masukan:** rerata 28,0 kata, simpangan baku 4,1, verba ringan 2,4 per 100 kata,
enumerasi 11,9 per 1.000 kata.

**Draf:**

> Baterai nuklir tidak memakai reaksi fisi, melainkan peluruhan bahan radioaktif.
> Peluruhan itu melepaskan elektron yang menumbuk semikonduktor sehingga menghasilkan
> arus searah. Keunggulannya pada umur pakai yang panjang.

**Audit, apa yang masih terbaca sebagai AI:**

- Draf terlalu padat dibanding aslinya. Tiga kalimat menyusut dari tiga gagasan
  menjadi tiga kalimat pendek yang kehilangan tekstur.
- Kalimat ketiga masih klaim tanpa angka.
- Tidak ada pengakuan keterbatasan, padahal ini penanda kuat suara penulis.

**Revisi akhir:**

> Pada baterai nuklir tidak digunakan reaksi fisi, melainkan peluruhan bahan radioaktif.
> Peluruhan itu melepaskan elektron yang menumbuk semikonduktor dan menghasilkan arus
> searah. Keunggulannya ada pada umur pakai, karena sebagian jenis bertahan sampai
> puluhan tahun. Efisiensinya sendiri masih rendah.

**Metrik keluaran:** rerata 17,3 kata, simpangan baku 8,0, verba ringan 0, enumerasi 0.

**Perubahan:** pembuka formula dibuang, dua verba ringan dipadatkan, `merupakan` diganti,
`yang mana` dihapus, enumerasi `seperti` dan triplet dibuang, temuan disusul sebab
langsung, kalimat pendek penutup ditambahkan, keterbatasan diakui terbuka.

## Contoh kedua: kalke yang lolos seluruh metrik

Paragraf berikut lulus sembilan dari sembilan baris berambang. Ia tetap salah.

**Sebelum:**

> Enam teknologi pemungkin pada Gambar 3.12 adalah eksoskeleton, teknologi aditif,
> jaringan 5G dan seterusnya, realitas campuran, rantai blok industri, dan pesawat
> nirawak. Dua di antaranya berkaitan langsung dengan ekonomi sirkular. Teknologi aditif
> memungkinkan komponen pengganti dicetak sesuai kebutuhan sehingga produk lama dapat
> diperbaiki alih-alih dibuang. Rantai blok industri memungkinkan asal-usul dan riwayat
> sebuah komponen ditelusuri, dan ketertelusuran itulah syarat agar sebuah komponen
> bekas dapat dipercaya untuk dipakai ulang atau diremanufaktur.

**Sesudah:**

> Gambar 3.12 menyajikan enam teknologi pendukung utama: eksoskeleton, manufaktur
> aditif, jaringan 5G dan generasi berikutnya, realitas campuran, rantai blok industri,
> serta pesawat nirawak. Dua di antaranya berkaitan langsung dengan prinsip ekonomi
> sirkular. Manufaktur aditif memfasilitasi pembuatan suku cadang pengganti sesuai
> kebutuhan, sehingga memperpanjang masa pakai produk lama tanpa harus membuangnya.
> Sementara itu, rantai blok industri merekam riwayat serta asal-usul komponen sehingga
> keduanya dapat ditelusuri, dan ketertelusuran itu menjadi prasyarat bagi penggunaan
> ulang maupun proses remanufaktur.

**Yang berubah:** daftar dipindahkan ke belakang titik dua dan tidak lagi digantung pada
*adalah*; *teknologi pemungkin* diganti *teknologi pendukung utama*; *teknologi aditif*
diganti *manufaktur aditif*; *dan seterusnya* diganti *generasi berikutnya*; dua
*memungkinkan* diganti verba yang menyebut tindakan sebenarnya; dan klaim *menjamin
ketertelusuran* diturunkan menjadi *merekam sehingga dapat ditelusuri*, karena rantai
blok menjaga catatannya tidak berubah, bukan menjamin isinya benar.

Tidak satu pun dari perubahan itu terlihat oleh `scripts/metrik.py`. Inilah alasan
Langkah 5b tidak boleh dilewati.

## Contoh ketiga: personifikasi dan pembuka monoton yang lolos seluruh metrik

**Sebelum**, lulus seluruh baris berambang:

> Bacalah tabel itu dari atas ke bawah dan Anda akan melihat pola yang khas. Pada ambang
> 0,70 model sangat berhati-hati. Ia hanya menyalakan 23 alarm dan semuanya benar,
> sehingga presisinya sempurna. Harganya mahal, karena 45 kegagalan lolos tanpa
> peringatan. Pada ambang 0,10 model berubah menjadi sangat cerewet, karena ia menangkap
> 60 dari 68 kegagalan tetapi membayar keberanian itu dengan 87 alarm palsu.

**Sesudah:**

> Pada Tabel 5.3 dapat kita lihat kompromi antara presisi dan *recall* pada setiap ambang.
> Pada ambang 0,70, model bekerja sangat konservatif karena dari 23 peringatan yang
> dikeluarkan, semuanya adalah kegagalan aktual sehingga presisi mencapai 1,0000.
> Akibatnya, ada 45 kasus kegagalan yang terlewat dan *recall* hanya 0,3382. Sebaliknya,
> jika ambang diturunkan ke 0,10, model akan bekerja jauh lebih agresif dan berhasil
> menangkap 60 dari 68 kegagalan (*recall* 0,8824), tetapi juga menghasilkan 87 alarm
> palsu. Karena itu, presisinya turun menjadi 0,4082.

**Yang berubah:** pembuka berpola "Bacalah ... dan Anda akan melihat" dibuang;
*sangat berhati-hati* menjadi *sangat konservatif*; *berubah menjadi sangat cerewet* dan
*membayar keberanian itu* menjadi *bekerja jauh lebih agresif* dan *tetapi juga
menghasilkan*;
sedangkan *presisinya sempurna* dan *harganya mahal* diberi angka terukur, yaitu 1,0000,
0,3382, 0,8824, dan 0,4082. Perhatikan bahwa **tidak satu angka pun hilang, dan justru
bertambah**. Inilah pembeda antara perbaikan yang benar dan peringkasan yang merusak.

Versi Sesudah ini disunting ulang pada 1.7. Versi sebelumnya diambil dari bab diktat
versi Gemini dan masih memuat *merupakan*, *Namun, konsekuensinya adalah*, *namun* di
tengah kalimat, dan pembuka kosong *Pola hubungan ... memperlihatkan dinamika kompromi
tersebut secara konsisten*. Kalimat tentang ambang 0,10 kini dibuka dengan *Sebaliknya,
jika ambang diturunkan* supaya tidak membentuk pasangan sejajar *Pada ambang 0,70 ...
Pada ambang 0,10*, karena pasangan semacam itu ditandai AI pada pengukuran 26 Oktober
2026. Versi ini lulus seluruh baris berambang preset akademik, dengan kepadatan pemadat
75,9 per 1.000 kata.

## Rujukan

Kerangka putaran draf, audit, revisi akhir diwarisi dari skill `humanizer`, yang
bersumber pada halaman Wikipedia *Signs of AI writing*. Katalog pola dan preset suara
dalam skill ini dibangun dari pengukuran korpus tulisan penulis, bukan dari sumber itu.
Katalog kalke pada Langkah 5b dibangun dari penyuntingan diktat Penilaian Dampak dan
Keberlanjutan Lingkungan, 4 September 2026. Katalog personifikasi, register, pembuka
monoton, dan fusi kalimat pada Langkah 5c dan 5d, beserta seluruh bagian audit berkas
model lain, dibangun dari perbandingan Bab 5 dan Bab 6 diktat Machine Learning TMP507
versi Claude lawan versi Gemini, 9 September 2026. Tambahan versi 1.6 dibangun dari empat
latihan menulis yang dikoreksi langsung oleh penulis pada 24 Oktober 2026. Kaidah ejaan
dan bentuk baku pada tambahan 7 November 2026 merujuk pada EYD V dan KBBI Daring.
