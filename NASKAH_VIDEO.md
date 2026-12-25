# Naskah video demo (target 12-13 menit)

Judul: `101102400025_Ria Rahmadani_Demo-KB`. Resolusi minimal 720p, perbesar huruf terminal dan editor.
Jalankan `python main.py` dengan konfigurasi asli. Tutup jendela grafik untuk kembali ke menu.

## (a) Perkenalan, 0:00-1:00
"Saya Ria Rahmadani, NIM 101102400025. Karya saya simulasi robot pengantar obat di grid 20x20. Modulnya BFS, A*, dan logika fuzzy. Fuzzy menentukan ruangan mana yang didatangi dulu, algoritma pencarian menentukan jalurnya."

## (b) Program berjalan utuh, 1:00-4:00 (JANGAN dipotong atau dipercepat)
1. `python main.py`, tunjukkan menu.
2. Menu `9`: jelaskan tiga variabel fuzzy.
3. Menu `3`: biarkan animasi A* sampai selesai, lalu baca tabel urutan, biaya, dan simpul diperiksa (urutan awal: P2 > P6 > P4 > P7 > P1 > P3 > P5, biaya 127).
4. Menu `4`: titik awal `5,0`, tujuan `5,19`. "BFS 25 langkah tetapi biaya 69; A* 29 langkah, biaya 29."

## (c) Mengubah kondisi, 4:00-7:00 (JANGAN dipotong atau dipercepat)
1. Rintangan: menu `7`, sel `0,10`, nilai `0`. Lalu menu `4` dengan `5,0` ke `5,19`: biaya A* naik dari 29 menjadi 33.
2. Input fuzzy: menu `10` (kembalikan peta), menu `2`, `P5`, `10`. Menu `3`: P5 pindah dari urutan terakhir ke pertama, total biaya A* menjadi 139.
3. Algoritma: menu `1`, `bfs`, menu `3`: urutan sama, biaya menjadi 205.
4. Menu `10`, lalu menu `6` untuk dua skenario sekaligus.

## (d) Penjelasan kode inti, 7:00-11:30
- `search.py`: `bfs` (antrean FIFO, `induk`, hitungan diperiksa), `heuristik` (mengapa admissible), `astar` (heapq, g, f, himpunan tutup).
- `fuzzy_prio.py`: `_variabel` (fungsi keanggotaan dari config), 9 aturan, `hitung` (Mamdani, centroid), `tentukan_urutan` (prioritas tertinggi, seri dipilih yang terdekat).
- `config.json`: peta, tujuan, aturan.

## (e) Ringkasan hasil, 11:30-12:30
"Pada 8 pasangan titik, A* selalu berbiaya optimal dan memeriksa simpul lebih sedikit. BFS optimal dalam langkah, bukan biaya, dengan selisih terbesar 69 lawan 29. Perubahan urgensi mengubah urutan kunjungan. Keterbatasannya, pemilihan tujuan satu per satu belum tentu memberi total rute terpendek."
