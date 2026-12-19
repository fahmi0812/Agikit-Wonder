# Langkah 5b–5d: Kalke, Personifikasi, Register, dan Fusi Kalimat

### Langkah 5b. Uji kalke dan diksi (WAJIB)

Untuk setiap paragraf, ajukan satu pertanyaan: **kalimat bahasa Inggris apa yang ada di
balik kalimat ini?** Jika kalimat sumbernya dapat direkonstruksi klausa demi klausa,
kalimat itu belum ditulis dalam bahasa Indonesia, melainkan dialihbahasakan. Tulis ulang
gagasannya, bukan urutannya.

Pola kalke yang paling sering muncul, seluruhnya dari kasus nyata:

| Pola | Contoh buruk | Perbaikan |
|---|---|---|
| Kolokasi salah pasang | menghormati batas planet (*respecting planetary boundaries*) | selaras dengan batas daya dukung bumi. Yang dihormati itu orang atau aturan, bukan batas fisik |
| Verba Inggris dipaksa berimbuhan me- | meredistribusi, meremanufaktur | redistribusi, remanufaktur, dijadikan nomina yang sejajar di dalam daftar |
| Kata bentukan yang tidak hidup | teknologi pemungkin (*enabling*), nilai tertanam (*embedded*) | teknologi pendukung utama; nilai yang sudah tertanam di dalam produk |
| Urutan Inggris dipertahankan utuh | mengedarkan produk dan material pada nilai tertingginya | menjaga produk dan material tetap beredar pada nilai tertingginya |
| Verba dasar diterjemahkan mentah | menghapus limbah (*eliminate*), meregenerasi alam (*regenerate*) | menghilangkan limbah; memulihkan alam |
| Istilah Inggris dibiarkan telanjang | secara on-demand | sesuai kebutuhan, atau *on demand* dimiringkan dengan padanan dalam kurung |
| Klausa partisip di depan kalimat | Tinggal di Bogor, saya merasakan (*Living in Bogor, I...*) | Saya tinggal di Bogor dan merasakan |
| Istilah umum diterjemahkan kata per kata | armada pembangkit (*fleet*), garam lebur (*molten salt*), proyek paling maju (*most advanced*) | unit pembangkit; garam cair; proyek yang paling dekat dengan tahap operasi |
| Istilah teknis diterjemahkan harfiah | sapuan parameter (*parameter sweep*), skenario patahnya pipa besar (*large break*) | variasi parameter atau studi parametrik; kecelakaan kehilangan pendingin akibat pecahnya pipa berdiameter besar (*large break loss-of-coolant accident*, LB-LOCA) |
| Idiom Inggris dialihbahasakan | tidak datang tanpa harga (*does not come without a price*), pertama-tama berangkat dari (*first and foremost stems from*) | di balik keunggulan tersebut ada kendala; alasan pertama ... adalah |
| Dokumen dijadikan pelaku | Tulisan ini membahas (*This paper discusses*) | akademik: Pada tulisan ini dibahas, atau Penulis membahas; ajar: Pada tulisan ini kita akan membahas |
| Kiasan halus yang terdengar wajar | paling kokoh (*most robust*), selisihnya menyempit (*the gap narrows*), persoalan belum terjawab, tidak dapat dipinjam dari kajian lain (*borrowed*), bekerja paling baik (*performs best*), keuntungan emisi (*emission benefit*) | paling utama; selisihnya menurun; belum terselesaikan; tidak dapat dianggap sama dengan; bekerja optimum; emisi yang ditimbulkan |

Tiga teknik yang terbukti mengubah paragraf terjemahan menjadi mengalir:

1. **Daftar didahului titik dua, bukan digantung pada "adalah".** "Enam teknologi
   pemungkin pada Gambar 3.12 adalah A, B, C" menjadi "Gambar 3.12 menyajikan enam
   teknologi pendukung utama: A, B, C". Teknik ini untuk kalimat yang memang kalke dari
   *are*, bukan untuk menghapus setiap *adalah*. Penulis PRIB justru memakai daftar yang
   digantung pada *adalah*, terutama pada tulisan pendek (bagian 2.2 dan 2.15
   `voice-prib-id.md`).
2. **Biarkan verba bekerja.** Rangkaian *adalah*, *memungkinkan*, *merupakan* diganti
   verba yang menyebut tindakannya: menyajikan, memfasilitasi, merekam, memperpanjang.
3. **Pilih istilah yang hidup di lapangan.** *manufaktur aditif*, bukan *teknologi
   aditif*. *generasi berikutnya*, bukan *dan seterusnya*.

Empat rambu supaya perbaikan ini tidak berbalik merusak:

- **Jangan menukar kalke dengan register birokratis.** "Sasaran itu kehilangan
  instrumen operasionalnya" tidak lebih baik daripada terjemahan harfiah. Sebut tempat
  atau tindakan yang bisa dibayangkan pembaca, misalnya lantai produksi.
- **Jangan menggabung beberapa kalimat menjadi satu kalimat panjang bertitik koma
  berantai.** Ritmenya rata dan simpangan bakunya turun. Pertahankan kalimat pendek
  sebagai penutup paragraf.
- **Periksa maknanya tidak ikut bergeser.** "Mempertahankan siklus material di dalam
  rantai nilai" bukan padanan "menjaga material tetap berada di dalam perekonomian":
  yang dijaga itu materialnya, bukan siklusnya, dan rantai nilai lebih sempit daripada
  perekonomian.
- **Verba yang lebih mengalir jangan sampai melebihkan klaim.** "Rantai blok menjamin
  ketertelusuran" melebihi kenyataannya; rantai blok merekam riwayat sehingga dapat
  ditelusuri, dan tidak menjamin isi catatannya benar. Pada teks teknis, ketepatan
  mengalahkan kelancaran.

Jika satu istilah dipakai berulang kali, putuskan istilahnya **sekali di depan** bersama
penulis, lalu terapkan ke seluruh dokumen dan dokumen bersaudaranya. Menggantinya satu
per satu sambil menyunting akan meninggalkan campuran istilah yang lebih kacau daripada
keadaan awal.

### Langkah 5c. Uji personifikasi, register, dan pembuka kalimat (WAJIB)

Tiga tell pertama tidak terlihat oleh `scripts/metrik.py` sama sekali, dan ketiganya
adalah penanda paling kentara bahwa sebuah teks teknis ditulis model. Tell keempat dihitung oleh skrip sejak versi 1.6, sedangkan tell kelima dan keenam belum
dapat dihitung.

**1. Benda mati tidak punya watak.** Model, program, persamaan, algoritma, dan data
tidak malas, tidak berani, tidak cerewet, tidak tahu, dan tidak sakit. Ganti dengan
istilah rekayasa yang menyebut perilakunya secara terukur.

| Ditolak | Dipakai |
|---|---|
| model yang paling malas | model acuan naif (*baseline naive model*) |
| model berubah menjadi sangat cerewet | model bertindak lebih sensitif dalam mendeteksi |
| model menjadi lebih berani | model bertindak kurang selektif |
| persamaan tahu bahwa yang satu lebih mahal | fungsi biaya secara eksplisit memperhitungkan asimetri kerugian |
| penyakit model, model menderita ragam tinggi | kendala model, masalah generalisasi model |
| model menghafal jawaban | model mengalami memorisasi data alih-alih generalisasi |
| menaklukkan AND dan OR | mampu memisahkan ruang fitur secara linear pada AND dan OR |
| XOR menceritakan hal yang sama sekali lain | kegagalan representasi batas keputusan linear pada XOR |
| tumpukan sedalam apa pun runtuh | degradasi komposisi matriks linear |
| tidak ada hal yang gaib di dalamnya | komposisi fungsi parametrik yang dapat diturunkan |

Batasnya di mana. Metafora mati yang sudah baku di literatur teknik tetap boleh,
misalnya *gradien lenyap*, *ReLU mati*, *kurva mendatar*, dan *sinyal merambat*. Yang
dilarang adalah watak, niat, dan emosi yang diberikan kepada benda mati.

**2. Frasa kolokial diganti register baku perguruan tinggi.**

| Ditolak | Dipakai |
|---|---|
| mengganggu tidur teknisi tanpa alasan | memicu inspeksi lapangan yang tidak diperlukan |
| bergantung pada nasib | rentan terhadap variasi acak pemilihan sampel |
| secara telanjang | secara jelas dan terukur |
| tukar gulingnya | kompromi (*trade-off*) operasional |
| goyangan, bergoyang | fluktuasi, variabilitas |
| wajah bias tinggi | indikator karakteristik bias tinggi |
| berayun dari 60 sampai 78 | berfluktuasi antara 60 hingga 78 |
| menghamburkan waktu tanpa hasil | konvergensi terlalu lambat untuk anggaran epoch yang tersedia |
| mengupas, mengupas tuntas | membahas, menguraikan |

Rambunya sama seperti Langkah 5b, yaitu **jangan menukar frasa kolokial dengan register
birokratis.** "Beban kerugian berupa waktu kerja personil" tidak lebih baik daripada
"biaya satu jam kerja teknisi". Yang dibuang nada santainya, bukan bendanya.

Tabel ini berlaku untuk register `akademik` dan `ajar`. Jika penulis memang meminta
tulisan santai, misalnya komentar media sosial atau penjelasan populer, ikuti bagian 2.13
`voice-prib-id.md`: kata penghubung dan perbandingan tetap baku (*seperti*, *dan*,
*sehingga*, *kemudian*), sedangkan unsur santai hanya muncul pada verba dan keterangan
(*gampangnya*, *nembus*, *muter*, *ga*).

**3. Pembuka kalimat berulang yang monoton.** Model cenderung membuka penjelasan dengan
kalimat pendek berpola tetap, lalu mengulanginya di tiap subbab. Satu kali tidak jadi
soal, tetapi lima kali dalam satu bab langsung terbaca sebagai keluaran model.

Cari pola berikut, lalu pastikan sisanya nol atau satu saja per dokumen:

`Pertanyaannya sederhana.` `Gagasannya sederhana.` `Idenya sesederhana.`
`Hasilnya tegas.` `Prosedurnya begini.` `Cara membacanya begini.`
`Jawabannya, buang saja.` `Mari kita lihat.` `Mari kita mulai.`
`Daripada mempercayai uraian itu begitu saja.` `Perhatikan bahwa.`
`Tiga hal langsung terlihat.` `Ada dua penyakit pokok.` `Seberapa jauh kemampuan X?`
`Konsekuensinya,` `Di situlah ... yang sebenarnya.`

Penulis menilai *Konsekuensinya* terlalu terasa sebagai keluaran AI. Pakai *Karena itu*
atau *Akibatnya*, dan jangan membuka dua kalimat berturut-turut dengan penghubung yang
sama.

Gantinya bukan menghapus kalimat itu, melainkan menyatukannya dengan kalimat sesudahnya
sehingga gagasannya dibawa oleh satu kalimat penuh. "Prosedurnya begini. Data latih
dibagi acak menjadi $k$ bagian." menjadi "Pada prosedur ini, himpunan data latih dibagi
secara acak menjadi $k$ bagian yang berukuran setara."

**4. Penyangkalan antisipatif: *X, bukan berarti Y* dan kerabatnya.** Model gemar
menyangkal kesimpulan yang tidak pernah diajukan pembaca, lalu menyatakan maksudnya lewat
kontras. Penulis menilai pola ini sebagai AI slop yang paling mudah dikenali. Bentuknya:

`Ini bukan berarti ...` `Hal ini bukan berarti ...` `X, bukan berarti Y.`
`bukan sekadar X, melainkan Y` `bukan X, melainkan Y` di ujung kalimat atau paragraf

Tindakannya adalah menghapus penyangkalan itu dan menyatakan isinya secara positif. Jika
salah paham yang hendak dicegah memang nyata, tulis fakta yang benar sebagai kalimat biasa,
sebaiknya dengan angka atau rujukan.

> **Sebelum:** Efisiensi motor listrik sangat tinggi. Ini bukan berarti emisinya otomatis
> rendah.
>
> **Sesudah:** Efisiensi motor listrik sangat tinggi, tetapi emisinya tetap bergantung pada
> sumber listrik yang mengisi baterainya.

Sasarannya nol per dokumen. `scripts/metrik.py` melaporkan jumlahnya pada baris
Penyangkalan antisipatif beserta contohnya. *tidak berarti* dalam makna statistik
("perbedaannya tidak berarti") tidak dihitung dan tidak perlu disunting.

**5. Kalimat pembuka penanda arah.** Kalimat yang hanya mengumumkan topik paragraf, tanpa
membawa fakta, menjadi sumber kalimat AI terbanyak pada esai FCEV (26 Oktober 2026).
Contohnya:

`Kemudian ada tantangan infrastruktur.` `Peluang yang menurut saya paling kuat datang dari
sumber energinya.` `Selain itu X harus bersaing dengan Y.` `Di Indonesia, X sudah mulai
diuji dengan infrastruktur yang nyata.` `Angka ini menunjukkan bahwa ...`
`Kendala lain yang disebutkan adalah A dan B.`

Penghubung di depan kalimat tidak menolongnya, karena *Kemudian ada tantangan
infrastruktur.* tetap ditandai AI walaupun sudah berpenghubung. Tindakannya adalah
menyatukan pengumuman topik itu dengan fakta pertama paragrafnya, sehingga kalimat pembuka
sudah membawa angka, nama, atau tanggal.

> **Sebelum:** Kemudian ada tantangan infrastruktur. Sepanjang yang saya temukan, stasiun
> pengisian hidrogen di Indonesia baru tiga ...
>
> **Sesudah:** Kemudian infrastrukturnya pun masih terbatas, karena sepanjang yang saya
> temukan stasiun pengisian hidrogen di Indonesia baru tiga ...

Untuk mengujinya, hapus kalimat itu lalu periksa apakah ada informasi yang hilang. Jika
tidak ada, satukan dengan kalimat sesudahnya. Sasarannya nol atau satu per dokumen.

**6. Paragraf fakta berderet dan mekanisme berurutan baku.** Pada uji 18 November 2026,
suntingan skill di Claude membuat tujuh dari sembilan paragraf teks baterai nuklir
berpeluang AI 0,00, tetapi dua paragraf tetap 0,87. Keduanya justru paragraf yang paling
sedikit berubah. Paragraf pertama mendaftar pengumuman produk secara kronologis (tanggal,
lembaga, *mengumumkan* atau *memperkenalkan*, lalu spesifikasi), dan paragraf kedua
menjelaskan mekanisme betavoltaik dalam urutan buku teks (partikel, semikonduktor,
pasangan muatan, sambungan p-n, arus, pelindung). Kedua paragraf itu juga ditandai AI pada
teks mentah dan pada suntingan Gemini. Paragraf RTG dan Voyager yang sama faktualnya turun
ke 0,00 setelah faktanya dijadikan bukti klaim lewat *karena*.

Tindakannya adalah mengikat fakta pada klaim yang sudah ada di naskah, tanpa menambah fakta
baru. Jadikan fakta itu bukti dengan *karena* atau *sehingga*, bandingkan dua angka yang
sudah ada di naskah, atau buka dari akibat yang dapat diamati lalu mundur ke penyebabnya.
Urutan kronologis dan urutan mekanisme boleh dipertahankan jika pembaca memang
membutuhkannya, misalnya pada bab ajar. Temuan ini baru berasal dari satu teks, jadi
perlakukan sebagai pemeriksaan, bukan larangan (bagian D13 katalog).

### Langkah 5d. Fusi kalimat terfragmentasi

Rangkaian kalimat pendek satu klausa yang berderet adalah tell yang berlawanan arah
dengan kalimat nomina panjang, dan sama kentaranya. Ciri terukurnya adalah rerata
panjang kalimat di bawah 16 kata disertai proporsi kalimat sepuluh kata ke bawah di
atas 30 persen.

Gabungkan dua atau tiga kalimat pendek yang berurutan menjadi satu kalimat majemuk
bertingkat, memakai konjungsi yang menyebut hubungannya, yaitu *karena*, *sehingga*,
*sedangkan*, *sebab*, *sebagaimana*, *meskipun*, dan *apabila*. Bukan memakai koma dan
kata *dan* berderet, sebab itu cara termalas dan langsung menaikkan baris koordinasi
pada skrip metrik.

**Sebelum**, rerata 14,1 kata:

> Sampai di sini neuron itu belum berbeda dari regresi linear. Perbedaannya baru muncul
> pada langkah terakhir. Nilai $z$ tidak langsung dikeluarkan, melainkan dilewatkan dulu
> pada suatu fungsi aktivasi.

**Sesudah**, rerata 18,0 kata:

> Sampai di sini tahapan pra-aktivasi masih identik dengan operasi regresi linear.
> Perbedaan fundamentalnya baru terletak pada tahapan berikutnya, sebab nilai $z$ tidak
> langsung dikeluarkan melainkan ditransformasikan lebih dahulu melalui suatu fungsi
> aktivasi taklinear.

Tiga rambu supaya fusi ini tidak merusak yang lain:

- **Sisakan kalimat pendek sebagai penutup paragraf.** Kalau semua kalimat dipanjangkan,
  simpangan bakunya justru turun dan teksnya kembali terasa rata.
- **Jangan menghapus gagasan sambil menggabung.** Ini kesalahan yang paling sering
  terjadi. Hitung gagasan pada versi lama, lalu pastikan jumlahnya sama pada versi baru.
- **Jangan menghapus demonstratif dan penanda kelonggaran.** Kata *itu*, *tersebut*,
  *akan*, *dapat*, dan *sudah* adalah bagian dari suara penulis. Menggabung kalimat
  sambil membuangnya akan menjatuhkan kepadatan kata pemadat jauh di bawah pita korpus.
  Pada satu kasus nyata, kata *itu* turun dari 108 menjadi 13 kejadian dan kepadatan
  pemadat jatuh dari 77,4 ke 54,3.
