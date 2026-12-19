# Riwayat Versi (1.0–1.7.2) dan Pengukuran Detektor Pihak Ketiga

## Riwayat versi 1.0–1.7.2

Riwayat singkat. 1.0 rilis awal. 1.1 memperbaiki deteksi verba ringan dan menambah
metrik kalimat panjang. 1.2 mengkalibrasi ulang seluruh ambang ke rentang korpus yang
sebenarnya, setelah terbukti ambang 1.0 dan 1.1 menghukum tulisan manusia penulis
sendiri, dan menetapkan bahwa suara penulis menang atas skor detektor. 1.3 menegaskan
posisi skill sebagai penyiap draf untuk disunting manusia, melengkapi matriks bukti
detektor tujuh pengukuran, dan mengoreksi rentang diagnostik kepadatan pemadat ke 73
sampai 139. 1.4 menambahkan Langkah 5b tentang kalke dan diksi sebagai langkah wajib,
setelah satu bab diktat lulus sembilan dari sembilan metrik tetapi tetap terbaca sebagai
terjemahan, dan menambahkan bagian kaidah yang sering terlewat setelah aturan tanda
pisah terbukti keliru diterapkan sampai menghapus tanda hubung pada bentuk ulang.
1.5 menambahkan Langkah 5c tentang personifikasi, register kolokial, dan pembuka kalimat
monoton, menambahkan Langkah 5d tentang fusi kalimat terfragmentasi, menambahkan bagian
audit untuk berkas yang sudah disunting model lain, serta membetulkan ambang kepadatan
pemadat pada Langkah 7 yang masih tertulis 45 padahal seharusnya 73. Seluruh tambahan
itu lahir dari perbandingan langsung dua bab diktat versi Claude lawan versi Gemini pada
9 September 2026, ketika penulis menilai bahasa Indonesia versi Gemini lebih baik
sedangkan versi Gemini ternyata menghapus rujukan silang dan angka terverifikasi.
1.6 membetulkan nama langkah dari *kalkir* menjadi *kalke* (sinonim *pinjam terjemah*,
KBBI), karena *kalkir* adalah kertas jiplak dan bukan istilah linguistik. Versi ini juga
menambah enam baris tabel kalke, melarang kalimat penutup berbentuk punchline atau
paralelisme retoris, menegaskan bahwa kalimat pendek boleh disambung kata penghubung,
menambah larangan *Konsekuensinya* dan *Sedangkan* di awal kalimat, serta menambah aturan
register santai, glosarium akronim pada kemunculan pertama, *dapat* pada klaim kemampuan,
larangan pola penyangkalan *X, bukan berarti Y*, dan *membahas* sebagai pengganti
*mengupas* pada register akademik. Pola penyangkalan kini juga dihitung oleh
`scripts/metrik.py`. Seluruhnya lahir dari empat latihan menulis yang dikoreksi langsung oleh
penulis pada 24 Oktober 2026: komentar media sosial tentang perubahan iklim, penjelasan
santai tentang fuel cell, esai akademik tentang reaktor cepat berpendingin timbal, dan
esai akademik tentang mobil listrik. 1.7 menambah pengukuran GPTZero kedelapan dan
kesembilan pada model 4.1m, keduanya teks buatan yang hampir atau sama sekali tidak disunting:
esai kebijakan tentang rencana PLTN (AI 31 persen) dan esai ensiklopedis tentang fuel cell
(AI 4 persen). Keduanya menyimpang jauh dari pola 1 sampai 2 persen human pada pengukuran
Agustus. `scripts/metrik.py` naik ke versi 1.4 dengan dua diagnostik baru, yaitu triplet
tanpa *seperti* dan kalimat pendek lepas tanpa penghubung. Versi ini juga menambah aturan
*saya* untuk esai yang dituturkan penulis sendiri (dicabut untuk register akademik dan
ajar pada 7 November 2026), dan pola pembuka *Yang baru adalah X*
yang diganti penulis menjadi kalimat berpenghubung *Kemudian*. Tiga pengukuran berikutnya
pada hari yang sama melengkapi tabel detektor menjadi dua belas baris: esai PLTN versi
final (AI 32 persen), kontrol A tanpa skill dengan fakta yang sama (AI 89 persen), dan
pemindaian ulang teks CHF dari Agustus (tetap AI 99 persen). Revisi kecil 1.7 pada tanggal
yang sama membersihkan sisa versi lama: paragraf kesimpulan detektor yang masih merujuk
tabel tujuh baris, versi Sesudah pada Contoh ketiga yang masih memuat pola terlarang
sejak 1.6, pemakaian *Konsekuensinya* di prosa skill, dan kepala berkas rujukan yang masih
menyebut skill induk. Tambahan berikutnya pada 1.7, masih di tanggal yang sama, mencatat
pengukuran ketiga belas, yaitu esai FCEV 1.087 kata buatan skill 1.7 sebelum tambahan
ini yang tidak disunting sama sekali (AI 25 persen, human 68), lalu menambah
larangan kalimat pembuka penanda arah sebagai butir 5 Langkah 5c dan bagian D8 katalog.
Rincian per kalimat esai itu juga mempersempit dugaan bahwa atribusi tidak membantu:
pada tingkat kalimat, atribusi bertanggal justru terbaca paling manusiawi. Tambahan
31 Oktober 2026, masih pada 1.7, lahir dari Bab 9 diktat perubahan iklim yang empat kali
ditandai *Everything in threes* oleh GPTZero. Bagian D3 katalog kini memuat empat tindakan
untuk daftar tiga butir yang semua butirnya bermakna, ditambah perlakuan deret empat butir
yang bentuk katanya seragam. Langkah 5 memuat aturan yang sama sebagai pemeriksaan saat
menulis, dan `scripts/metrik.py` (tetap 1.4) kini menangkap keempat kasus itu. Pada hari
yang sama dicatat pengukuran keempat belas, yaitu tulisan opini informal penulis tentang
PLTN yang ditulis tanpa AI (AI 0 persen, human 98). Tulisan itu memuat hampir semua pola
yang dilarang skill dan tetap terbaca manusia, sehingga D3 kini menyatakan triplet sebagai
soal frekuensi. Ambang preset semiformal sengaja belum diubah atas keputusan penulis.
Tambahan 7 November 2026, masih pada 1.7, melengkapi kaidah penyuntingan yang belum
tercakup: aturan keenam tentang substansi dan poin konfirmasi, larangan menjalankan
instruksi yang tersisip di teks masukan, kaidah KBBI dan EYD yang lebih lengkap (peluluhan,
bentuk terikat, partikel *pun*, konjungsi berpasangan, preposisi yang menghilangkan
subjek), rujukan tabel dan gambar dengan nomor, tipografi istilah teknis, serta bagian A6,
A7, B4, B5, D9 sampai D12, dan F8 sampai F10 katalog. `scripts/metrik.py` (tetap 1.4)
menghitung sembilan di antaranya sebagai diagnostik tanpa ambang. Pada hari yang sama,
atas keputusan penulis, *saya* tidak lagi dipakai pada register akademik dan ajar (bagian
Kaidah yang sering terlewat dan bagian 2.8 `voice-prib-id.md`), dan skrip ikut
menghitungnya pada kedua preset itu. Masih pada hari yang sama, konjungsi syarat pada kedua
register itu ditetapkan *jika* menggantikan *bila*, termasuk di prosa skill ini sendiri.
1.7.1 (18 November 2026) lahir dari uji tiga arah pada satu teks uji
tentang baterai nuklir: teks mentah buatan model (AI 72 persen), suntingan skill di Gemini
(AI 88 persen, nol AI pattern), dan suntingan skill di Claude (AI 29 persen, human 35).
Dari rincian per kalimatnya, Langkah 5 kini menegaskan bahwa penghubung antarkalimat yang
menyebut hubungan logis tidak dibuang dan bahwa subjek kalimat tidak berupa nominalisasi
abstrak, Langkah 5c menambah butir 6 tentang paragraf fakta berderet dan penjelasan
mekanisme berurutan baku, Langkah 7 mewajibkan kalimat penutup membawa informasi baru, dan
Langkah 8 dibetulkan menjadi enam hal. Bagian Detektor pihak ketiga kini memuat tujuh
belas pengukuran. 1.7.2 (18 November 2026) membuka preset suara untuk pengguna lain:
Langkah 4 kini mengenali berkas preset apa pun bernama `references/voice-*.md`,
`references/voice-template-id.md` ditambahkan sebagai kerangka kosong, dan README memuat
prompt siap pakai untuk menyusun preset dari tulisan sendiri. Aturan penyuntingan tidak
berubah.

## Detektor pihak ketiga

**Aturan utama: suara penulis menang, skor detektor kalah.** Jika keduanya bentrok,
pilih suara penulis, laporkan skornya apa adanya, dan jangan menyunting demi angka.
Ini keputusan penulis, bukan asumsi.

Alasannya ada pada bukti, bukan pada prinsip saja. Tujuh belas pengukuran GPTZero, dicatat
dengan versi modelnya:

| Teks | Sumbu yang disetel | Model | Skor human |
|---|---|---|---|
| Potongan 516 kata paper manusia | (tulisan penulis) | 4.9b | 100 persen |
| Paper Pengabdian v2 penuh | (tulisan penulis) | 4.9b | 98 persen |
| Paper SNIV penuh | (tulisan penulis) | 4.9b | 80 persen |
| Teks buatan setelah disunting tangan penulis | suntingan manusia | 4.1m | 45 persen |
| Teks buatan mampat, lulus semua metrik | ritme dan sintaksis | 4.1m | di bawah 45 |
| Teks buatan berkekhususan tinggi | sitasi, tahun, nilai terukur | 4.1m | 2 persen |
| Teks buatan longgar setara korpus, lulus 9 dari 9 | kepadatan pemadat 122 | 4.1m | 1 persen |
| Esai PLTN 1.270 kata, buatan skill 1.6, lulus 9 dari 9, disunting tangan dua kalimat | genre esai kebijakan, sumber berita berbahasa Indonesia | 4.1m | 60 persen (AI 31, mixed 9) |
| Esai fuel cell 1.020 kata, buatan, tidak disunting sama sekali | genre ensiklopedis, nyaris tanpa atribusi | 4.1m | AI 4 persen |
| Esai PLTN versi final (setelah triplet diperbaiki, 0 temuan AI pattern) | sama dengan baris esai PLTN | 4.1m | AI 32 persen, human 59 |
| Kontrol A: esai PLTN tanpa skill, fakta sama, 1.096 kata, 26 Oktober 2026 | tanpa aturan apa pun | 4.1m | AI 89 persen, human 0 |
| Kontrol detektor: teks CHF 580 kata (pertama kali dipindai 14 Agustus, AI 99), dipindai ulang 26 Oktober 2026 | tidak ada, teks sama persis | 4.1m | AI 99 persen, tidak berubah |
| Esai FCEV 1.087 kata, buatan skill 1.7, lulus 9 dari 9, tidak disunting sama sekali, 26 Oktober 2026 | genre esai kebijakan teknis, 0 AI pattern, 0 AI vocab | 4.1m | AI 25 persen, mixed 7, human 68 |
| Opini informal PLTN 678 kata, ditulis penulis tanpa AI, 31 Oktober 2026 | (tulisan penulis) | 4.1m | AI 0 persen, mixed 2, human 98; 1 AI pattern (triplet) |
| Teks uji baterai nuklir 665 kata, buatan Claude tanpa skill, sengaja memuat pola AI, 18 November 2026 | tanpa aturan apa pun | 4.1m | AI 72 persen, mixed 28, human 0; 6 AI pattern |
| Teks yang sama disunting skill 1.7 di Gemini, lulus 9 dari 9 | aturan skill dijalankan Gemini | 4.1m | AI 88 persen, mixed 10, human 2; 0 AI pattern |
| Teks yang sama disunting skill 1.7 di Claude, lulus 9 dari 9 | aturan skill dijalankan Claude | 4.1m | AI 29 persen, mixed 37, human 35; 0 AI pattern |

Tujuh baris pertama berasal dari pengukuran Agustus 2026. Di sana, teks berkekhususan
tinggi dan teks longgar setara korpus duduk di ujung berlawanan dari setiap sumbu yang
dapat disetel, tetapi skornya hampir sama (2 dan 1 persen), sedangkan teks berstruktur
sama yang melewati suntingan tangan penulis melompat ke 45 persen. Dari situ ditarik
kesimpulan bahwa detektor tidak membaca sumbu yang dapat disetel aturan gaya, melainkan
distribusi statistik keluaran model itu sendiri. Model detektor terbaru (4.9b, rilis 12
Agustus 2026) memang dipertajam secara eksplisit terhadap Claude 5. Enam baris berikutnya melemahkan kesimpulan itu, seperti diuraikan di
bawah. Baris keempat belas adalah garis dasar tulisan penulis pada topik PLTN, dan tiga baris
terakhir adalah uji tiga arah 18 November 2026.

**Catatan pengukuran kedelapan dan kesembilan (26 Oktober 2026).** Esai PLTN dipindai
sebelum empat triplet yang ditandai GPTZero diperbaiki, dengan suntingan tangan hanya dua
kalimat: *kita akan membahas* menjadi *saya akan membahas*, dan *Yang baru adalah Peraturan
Pemerintah Nomor 40* menjadi *Kemudian ada peraturan terbaru melalui Peraturan Pemerintah
Nomor 40*. Esai fuel cell berasal dari sesi sebelumnya dan tidak disunting sama sekali.
Keduanya mengungguli teks yang disunting tangan lebih banyak (45 persen) pada model yang
sama, sehingga kesimpulan di atas belum dapat dipertahankan utuh.

Perbandingan metrik keduanya (skrip 1.4):

| Metrik | Fuel cell (AI 4%) | PLTN (AI 31%) |
|---|---|---|
| Simpangan baku | 6,4 | 8,5 |
| Kalimat 10 kata ke bawah | 12,5% | 23,9% |
| Kalimat 28 kata ke atas | 5,4% | 12,7% |
| Kepadatan pemadat | 96,9 | 80,4 |
| Kalimat pendek lepas | 3 | 7 |
| Atribusi ke lembaga atau orang | hampir tidak ada | hampir di setiap klaim |

Dugaan awal bahwa atribusi membantu sempat melemah (lihat catatan pengukuran ketiga
belas di bawah), karena teks yang nyaris tanpa atribusi
justru mendapat skor lebih baik. Yang konsisten pada kedua teks adalah tanda yang diberikan
GPTZero pada tingkat kalimat. Kalimat pendek lepas (*Kondisi di bumi berbeda.*) dan triplet
ditandai AI, sedangkan kalimat bertingkat yang menyebut sebab atau syarat secara konkret
ditandai paling manusiawi. Pola pertama sejalan dengan kebiasaan penulis pada bagian 2.15
`voice-prib-id.md`.

**Uji pembanding 26 Oktober 2026.** Tiga kemungkinan penyebab kenaikan skor diuji
sekaligus, yaitu kalibrasi ulang detektor, pergantian model penulis, dan aturan skill.
Teks CHF yang pada 14 Agustus mendapat AI 99 persen dipindai ulang dengan 4.1m dan tetap
99 persen, sehingga detektornya tidak berubah. Esai PLTN yang ditulis hari yang sama oleh
model yang sama tanpa skill (kontrol A) mendapat AI 89 persen, sedangkan versi dengan skill
mendapat 32 persen. Selisih itu hanya dapat dijelaskan oleh aturan skill. Teks CHF sendiri
ditutup dengan punchline (*dan itulah harga dari keselamatan*), pola yang baru dilarang
pada versi 1.6.

Ada tiga temuan pendukung dari rincian hasil pemindaian:

1. **AI pattern bukan penentu skor.** Setelah empat triplet diperbaiki, temuan "Everything
   in threes" pada esai PLTN turun dari 4 menjadi 0, tetapi skornya tetap (31 menjadi 32
   persen). Kontrol A hanya memiliki 2 triplet, tetapi skornya 89 persen. GPTZero sendiri
   menyatakan bahwa pola itu tidak terikat langsung dengan skor. Triplet tetap layak
   diperbaiki demi gaya (D3), bukan demi skor.
2. **Kalimat pendek berpenghubung justru terbaca manusiawi.** *Akibatnya jadwal menjadi
   sangat sempit.* termasuk lima kalimat paling manusiawi di esai PLTN, sedangkan *Kondisi
   di bumi berbeda.* (esai fuel cell) dan *Pada aturan lama, nuklir ditempatkan sebagai
   pilihan terakhir.* ditandai AI. Ini mendukung bagian 2.15: yang bermasalah adalah kalimat
   pendek yang berdiri tanpa penghubung, bukan panjangnya.
3. **Pasangan kalimat sejajar ditandai AI.** Dua kalimat AI teratas di esai PLTN adalah
   pasangan *Pada aturan lama, ... Pada aturan yang baru, ...*. Paralelisme retoris ternyata
   juga terbaca di tengah paragraf, bukan hanya di kalimat penutup.

Ketiganya tetap pengamatan dari sedikit teks, dan aturan utama bagian ini tetap berlaku:
suara penulis menang atas skor.

**Catatan pengukuran ketiga belas (26 Oktober 2026).** Esai FCEV tentang peluang dan
tantangan mobil hidrogen di Indonesia mendapat skor terbaik di antara teks buatan, padahal
tidak disunting tangan sama sekali. Dari sekitar 49 kalimat, 25 condong ke AI dan 21
condong ke manusia, tetapi seluruh kalimat AI berlabel *Low AI impact*. Skornya berasal
dari banyak kalimat yang masing-masing sedikit condong ke AI, tanpa satu kalimat pun yang
mencolok. Rincian per kalimatnya memperlihatkan empat pola:

1. **Kalimat pembuka penanda arah menjadi sumber AI terbanyak.** Lihat butir 5 Langkah 5c.
2. **Kalimat pendek dengan penghubung atau partikel condong manusia, sedangkan yang tanpa
   itu condong AI.** *Hanya saja jaraknya masih lebih dari tiga puluh tahun.* dan *Manfaat
   lingkungannya pun jauh berkurang.* condong manusia, sementara *Skalanya saja yang masih
   sangat kecil.* dan *Standar itu belum sepenuhnya tersedia di dalam negeri.* condong AI.
   Ini pengukuran kedua yang mendukung bagian 2.15 `voice-prib-id.md`.
3. **Atribusi bertanggal terbaca paling manusiawi pada tingkat kalimat.** Satu-satunya
   kalimat berlabel *High Human impact* adalah *Dari sisi kebijakan, Kementerian ESDM sudah
   menerbitkan Peta Jalan Hidrogen dan Amonia Nasional pada pertengahan 2025.*, dan kalimat
   Hary Devianto beserta angka rupiahnya berlabel *Medium*. Karena itu dugaan bahwa
   atribusi tidak membantu, yang muncul setelah esai fuel cell, perlu dipersempit:
   atribusi membantu pada tingkat kalimat, walaupun tidak menentukan skor dokumen.
4. **Sikap penulis yang berpagar condong manusia.** *Dari uraian di atas, saya melihat ...*
   dan *Karena itu wajar bila ...* berlabel *Medium Human impact*, sedangkan kalimat yang
   memuat *tampaknya* dan *Perlu dicatat juga* berlabel *Low Human impact*.

Pasangan pembanding *Bila listrik dari suatu pembangkit ...* dan *Sebaliknya, mobil listrik
baterai ...* tetap ditandai AI walaupun kalimat keduanya sudah dibuka *Sebaliknya*, sehingga
temuan tentang pasangan kalimat sejajar pada uji pembanding di atas juga berlaku di sini.
Alasan yang diberikan GPTZero untuk kalimat AI berulang pada beberapa label, yaitu
*Predictable Syntax*, *Monotonous Syntax*, *Impersonal Tone* (untuk nominalisasi seperti
*keunggulan jarak tempuh* dan *kerugian efisiensinya*), serta *Sophisticated Clarity* dan
*Robotic Formality* (untuk istilah teknis). Dua label terakhir diabaikan sesuai tabel di
bawah.

**Catatan pengukuran keempat belas (31 Oktober 2026).** Penulis menulis opini informal
tentang kesiapan PLTN pertama tanpa bantuan AI, dengan kerangka berisi kata kunci dan data
terverifikasi dari Claude. Topiknya sama dengan esai PLTN buatan skill (AI 32 persen) dan
kontrol A (AI 89 persen). Hasilnya AI 0 persen, mixed 2, human 98, dengan keyakinan tinggi.
Tulisan itu memuat hampir semua pola yang dilarang skill: *Mari kita* dua kali, *Sedangkan*
dan *Sehingga* di awal kalimat, *yang mana*, *merupakan*, satu tanda pisah, sembilan
kalimat pendek tanpa penghubung, penutup kiasan (*dongeng sebelum tidur*), dan satu
triplet dengan *seperti* (*panas bumi, solar, dan angin*). GPTZero hanya menandai triplet
itu sebagai AI pattern, dengan label *1.6x more likely used by AI*, dan skor tetap AI 0
persen.

Kesimpulannya, pola terlarang di skill ini menggambarkan apa yang dilakukan model secara
berlebihan, bukan apa yang tidak pernah dilakukan manusia. Yang membedakan adalah
frekuensinya: satu triplet dalam 678 kata pada tulisan penulis, berbanding empat dalam
sekitar 200 kata pada potongan Bab 9 buatan model. Aturan-aturan itu tetap berlaku untuk
keluaran model, tetapi jangan dipakai untuk menilai tulisan penulis sendiri. Pada metrik
preset semiformal, tulisan ini gagal di simpangan baku (5,9), konektor (0,74), dan
*merupakan* (1,47) selain dua baris berbasis instruksi. Atas keputusan penulis, ambangnya
dibiarkan sampai ada tulisan informal kedua.

**Catatan pengukuran kelima belas sampai ketujuh belas (18 November 2026).** Satu teks uji
tentang baterai nuklir ditulis Claude tanpa skill, lalu disunting dengan skill yang sama di
Gemini dan di Claude. Ketiganya dipindai dengan 4.1m. Suntingan Gemini menghapus keenam AI
pattern dan meluluskan seluruh metrik, tetapi skornya naik dari AI 72 ke 88 persen dengan
subkelas tetap *pure_ai*. Suntingan Claude juga nol AI pattern dan lulus seluruh metrik,
dan skornya turun ke AI 29 persen dengan subkelas *mixed* jenis *concatenated*, artinya
detektor melihat campuran bagian manusia dan bagian AI. Karena aturannya sama, selisih 88
lawan 29 persen berasal dari cara model menjalankan aturan itu. Paket Gemini memakai
`INSTRUKSI.md` versi ringkas, dan Gemini menambah klaim yang tidak ada di naskah,
menurunkan konektor sampai 0,15 per 100 kata, mengganti kalimat berpenghubung dengan
nominalisasi, dan menambah kalimat penutup yang mengulang isi paragraf.

Rincian per kalimat suntingan Claude memperlihatkan dua hal. Kalimat paling manusiawi
adalah dua kalimat berpenghubung, *Karena itu, baterai nuklir cocok dipakai pada ...*
(dampak human 0,18) dan *Selain umurnya yang panjang, baterai nuklir juga andal di
lingkungan ekstrem.* (0,14). Ini pengukuran ketiga yang mendukung bagian 2.15
`voice-prib-id.md`. Kemudian, tujuh paragraf berpeluang AI 0,00, sedangkan paragraf
mekanisme betavoltaik dan paragraf pengumuman BV100 dan UKAEA tetap 0,87, seperti
diuraikan pada butir 6 Langkah 5c.

Daftar lengkap hipotesis yang sudah diuji dan gugur ada di bagian 6
`references/voice-prib-id.md`. Tidak ada resep andal untuk menaikkan skor. Yang ada
hanya resep untuk merusak tulisan sambil mengejarnya.

**Yang tetap berguna dari detektor.** Keluarkan blok metadata sebelum memindai. Pada
Paper SNIV, bagian yang ditandai AI adalah daftar afiliasi dan daftar pustaka, bukan
prosanya. Buang judul, daftar penulis, afiliasi, alamat, surel, dan daftar pustaka.
`scripts/metrik.py` sudah melakukannya otomatis untuk pengukurannya sendiri.

**Cara membaca temuan detektor.** Pilah alasannya, jangan turuti semuanya.

| Alasan detektor | Tindakan |
|---|---|
| Prosa lebih mampat daripada korpus penulis | **Perbaiki.** Longgarkan sampai setara korpus. |
| Pembuka kalimat seragam berderet | **Pertimbangkan.** Korpus penulis lebih parah. Tanpa ambang. |
| Koordinasi klausa | **Pertimbangkan.** Kontrol manusia 1,50 dan tetap 100 persen. |
| Technical jargon, istilah bidang | **Abaikan.** Kosakata wajib. |
| Overly formal, impersonal tone | **Abaikan.** Register memang menuntutnya. |
| Sophisticated clarity, mechanical precision | **Abaikan.** Keduanya memuji ketepatan. |

**Catat versi model detektornya.** Skor lintas versi tidak dapat dibandingkan. Pengujian
14 Agustus 2026 memakai dua model berbeda tanpa disadari (4.9b pada paper manusia, 4.1m
pada teks buatan), sehingga sebagian perbandingannya cacat. GPTZero merilis 4.9b pada 12
Agustus 2026 dengan peningkatan recall yang secara khusus menyebut Claude 5, GPT 5.6,
Gemini 3.6, dan Grok 4.5.

Karena itu, **setiap ambang yang dikalibrasi terhadap detektor punya masa pakai
hitungan minggu.** Ambang di skill ini dikalibrasi terhadap korpus tulisan penulis, yang
tidak berubah ketika detektor dimutakhirkan. Pertahankan begitu. Jika mencatat skor,
tulis versi modelnya, tanggalnya, dan panjang teksnya sekaligus.

**Jangan mengarang salah ketik atau cacat.** Korpus penulis memuat banyak salah ketik,
dan teks yang disunting penulis pun menyisakannya. Itu bukan izin untuk menyisipkannya
dengan sengaja. Menambahkan cacat palsu bukan menulis seperti penulis.
