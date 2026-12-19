# Kaidah EYD V dan KBBI yang Sering Terlewat

## Kaidah yang sering terlewat

**Tanda hubung bukan tanda pisah.** Aturan nol em dash dan en dash **tidak** berlaku
untuk tanda hubung (U+002D). Bentuk ulang wajib memakainya: *rata-rata*, *benar-benar*,
*alih-alih*, *berturut-turut*, *kira-kira*, *sama-sama*, *asal-usul*, *terus-menerus*,
*batas-batas*, *masing-masing*, *kehati-hatian*, *berlipat-lipat*. Kekeliruan ini pernah
terjadi dan menyebar ke empat bab sekaligus sebelum ketahuan.

Pemeriksaannya satu baris:

```bash
grep -noE "\b(\w+)[ \n]\1\b" berkas.md
```

Hati-hati pada positif palsu: *satu satuan massa* bukan bentuk ulang, begitu pula kata
yang kebetulan terulang di batas dua kalimat.

**`di mana` bukan pronomina relatif.** Ini kesalahan yang paling sering muncul pada teks
yang disunting model. *di mana* hanya dipakai sebagai keterangan tempat dan ditulis
terpisah. Bentuk "konvensi di mana baris menyatakan kelas aktual" diganti "konvensi yang
menempatkan kelas aktual pada baris". Cari `\bdi mana\b` lalu pastikan hasilnya nol pada
teks teknis. Bentuk `dimana` dan `yang mana` sebagai penghubung juga dilarang.

**Kata "oleh" setelah verba pasif berimbuhan di-.** Jika pelakunya disebut, pakai *oleh*:
dirumuskan oleh Komisi Eropa, dijanjikan oleh Industri 5.0, dilakukan oleh pemiliknya.
Menurut Tata Bahasa Baku Bahasa Indonesia, *oleh* membuat hubungan fungsi antarunsur
kalimat lebih tegas dan bernada formal. Pasif tanpa pelaku tetap apa adanya.

**`Sedangkan` bukan pembuka kalimat.** *Sedangkan* adalah penghubung di dalam kalimat.
Bentuk "... dasar desain sistem keselamatannya. Sedangkan, skenario itu ..." digabung
menjadi satu kalimat, atau diganti penghubung antarkalimat seperti *Sebaliknya*.

**Bentuk baku yang sering salah:** *linear* bukan *linier*, dan karena itu *taklinear*
bukan *nonlinier*. Pilih satu bentuk untuk seluruh dokumen, sebab model lain kerap
memakai *taklinear*, *nonlinier*, dan *linier* sekaligus di dalam satu berkas. Selain
itu *tolok ukur* bukan *tolak ukur*.

**Kata ganti orang pertama pada register akademik dan ajar.** *saya* tidak dipakai,
walaupun tidak dilarang secara mutlak oleh kaidah, karena tulisan akademik bertumpu pada
data dan argumen, dan banyak pedoman institusi meminta kata ganti lain. Gantinya, urut dari
yang paling diutamakan: kalimat pasif jika pelakunya tidak penting ("Data diolah dengan
..."), *penulis* atau *peneliti* jika pelakunya perlu disebut ("Penulis membahas ..."), dan
*kami* untuk tim peneliti pada paper berpenulis banyak. *kita* inklusif tetap boleh untuk
penalaran bersama pembaca, terutama pada register `ajar`. Kutipan langsung yang memuat
*saya* tidak disunting. Pada register `semiformal` yang dituturkan penulis sendiri, seperti
komentar media sosial atau opini informal, *saya* tetap sah. Rinciannya di bagian 2.8
`voice-prib-id.md`.

**Konjungsi syarat ditulis *jika*.** Pada register `akademik` dan `ajar`, padanan *if*
adalah *jika*, atau *apabila* jika ingin variasi yang sama formalnya. *bila* memang tercatat
di KBBI sebagai konjungsi, tetapi juga sebagai kata tanya *kapan*, dan pemakaian formalnya
kalah lazim, sehingga penulis memilih *jika*. Pada register `semiformal`, *bila* tetap boleh.
Kutipan langsung tidak disunting.

**Peluluhan KTSP.** Fonem awal *k*, *t*, *s*, dan *p* luluh setelah *me-* dan *pe-*,
termasuk pada kata serapan: *memengaruhi* (bukan *mempengaruhi*), *menyintesis*,
*menaati*, *menerjemahkan*. *merubah* keliru karena kata dasarnya *ubah*, jadi bentuknya
*mengubah*. Gugus konsonan tidak luluh: *menstabilkan*, *mentransmisikan*, *mempraktikkan*.

**Bentuk terikat ditulis serangkai.** *pascabencana*, *antarmodul*, *multidisiplin*,
*nonlogam*, *subbab*, *praproses*. Jika diikuti huruf kapital atau angka, pakai tanda
hubung: *pasca-Perang Dunia*, *non-ASN*. *antar jemput* tetap terpisah karena *antar* di
situ verba.

**Partikel *pun*.** Ditulis terpisah setelah kata tanya dan nomina (*apa pun*, *siapa pun*,
*data ini pun*), dan serangkai pada konjungsi baku (*meskipun*, *walaupun*, *maupun*,
*adapun*, *bagaimanapun*).

**Bentuk baku KBBI yang sering keliru:** *analisis* (bukan *analisa*), *praktik* (bukan
*praktek*), *risiko* (bukan *resiko*), *standardisasi* (bukan *standarisasi*),
*efektivitas* dan *aktivitas* (bukan *efektifitas*, *aktifitas*), *objek*, *izin*, *tampak*.

**Konjungsi berpasangan.** *Meskipun ..., tetapi ...* dan *Karena ..., maka ...* memakai
dua konjungsi untuk satu hubungan. Buang salah satunya. Lihat bagian A7 katalog.

**Preposisi yang menghilangkan subjek.** "Dalam penelitian ini menunjukkan ..." tidak
bersubjek. Pilih "Penelitian ini menunjukkan ..." atau pasif "Dalam penelitian ini
ditunjukkan ...". Lihat bagian A6 katalog.

**Rujuk tabel dan gambar dengan nomornya.** "tabel di bawah ini" dan
"grafik di atas" diganti "Tabel 4.2" atau "(Gambar 3.1)". Jika nomornya belum ada,
jangan dikarang. Masukkan ke poin konfirmasi (bagian D10 katalog).

**Tipografi istilah teknis.** Kode, perintah terminal, nama berkas, nama fungsi, dan kunci
JSON ditulis dengan huruf monospace dan tidak dimiringkan maupun diterjemahkan, misalnya
`metrik.py` dan `calculateStreaks()`. Istilah asing yang belum diserap KBBI dimiringkan.
Istilah yang sudah dipilih padanan Indonesianya ditulis tegak, dan padanan itu dipakai
terus sampai akhir dokumen. Nama produk, merek, dan organisasi ditulis tegak dengan
kapitalisasi aslinya, misalnya OpenFOAM, GitHub, dan PT Badak LNG.

**Istilah asing.** Miringkan dan beri padanan dalam kurung pada pemunculan pertama tiap
bab atau bagian. Jangan meninggalkan istilah Inggris berdiri telanjang di tengah prosa
Indonesia. Aturan ini juga berlaku untuk istilah yang sudah punya padanan Indonesia yang
lazim dan untuk akronimnya: *mesin pembakaran dalam (internal combustion engine)*, *arus
searah (DC)*. Penulis menambahkan keduanya sendiri ketika model melewatkannya.

**Klaim kemampuan diberi *dapat*.** Pernyataan tentang apa yang mampu dilakukan suatu
alat atau proses ditulis dengan *dapat*: "mobil listrik *dapat* mengubah lebih dari 77
persen energi", "arus yang tinggi *dapat* membangkitkan panas". Pernyataan status dan
keadaan terkini diberi penanda waktu, misalnya *Saat ini*.
