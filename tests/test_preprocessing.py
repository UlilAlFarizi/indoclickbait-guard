import numpy as np
from ml.preprocessing import (
    LexicalFeatureExtractor,
    build_feature_union,
    extract_lexical_features,
    find_trigger_words,
    preprocess_text,
)


def test_lexical_features_extracted_from_raw_text():
    judul_mentah = "7 Fakta VIRAL! Ternyata Begini, Nomor 3 Bikin Kaget?!"
    fitur = extract_lexical_features(judul_mentah)

    # Urutan: [!, ?, rasio_all_caps, panjang_karakter, jumlah_kata, diawali_angka, skor_pemicu]
    assert fitur[0] == 2.0  # dua tanda '!'
    assert fitur[1] == 1.0  # satu tanda '?'
    assert fitur[2] > 0.0   # kata 'VIRAL' terdeteksi ALL CAPS dari teks mentah
    assert fitur[3] == float(len(judul_mentah))
    assert fitur[4] == 9.0
    assert fitur[5] == 1.0  # listicle diawali angka 7
    assert fitur[6] >= 4.0  # fakta, viral, ternyata, begini, nomor 3, bikin kaget

    # Jika sudah di-lowercase, rasio ALL CAPS hilang menjadi 0.0
    fitur_lower = extract_lexical_features(judul_mentah.lower())
    assert fitur_lower[2] == 0.0


def test_find_trigger_words_indonesian_headlines():
    judul_clickbait = "TERNYATA Begini Sosoknya, Nomor 3 Bikin Kaget!"
    pemicu = find_trigger_words(judul_clickbait)
    assert "ternyata" in pemicu
    assert "begini" in pemicu
    assert "sosoknya" in pemicu
    assert "nomor 3" in pemicu
    assert "bikin kaget" in pemicu

    judul_formal = "Bank Indonesia Mempertahankan Suku Bunga Acuan Bulan Oktober"
    assert find_trigger_words(judul_formal) == []


def test_preprocess_text_retains_pointer_words_and_stems():
    teks = "Begini penjelasan Menteri yang mengumumkan kebijakan ini di Jakarta! https://contoh.id/berita"
    hasil = preprocess_text(teks)
    token = hasil.split()

    # Kata penunjuk tetap dipertahankan, sedangkan stopword umum & URL dihapus
    assert "begini" in token
    assert "ini" in token
    assert "yang" not in token
    assert "di" not in token
    assert "https" not in hasil
    # Kata berimbuhan berhasil di-stem oleh PySastrawi
    assert "jelas" in token
    assert "umum" in token


def test_hybrid_feature_union_non_negative_matrix():
    korpus = [
        "5 Potret Rumah Baru Artis Ini Bikin Melongo!",
        "Pemerintah Resmi Menetapkan Tarif Baru Tol Trans Jawa",
        "TERUNGKAP! Begini Kronologi Kejadian di Stasiun Manggarai?",
        "Timnas Indonesia Menang Dua Gol Tanpa Balas di Stadion Utama",
        "7 Rahasia Sukses Pengusaha Muda, Nomor 3 Bikin Kaget!",
        "Harga Beras di Pasar Induk Cipinang Stabil Pekan Ini",
    ]
    union = build_feature_union()
    matriks = union.fit_transform(korpus)

    assert matriks.shape[0] == len(korpus)
    assert matriks.shape[1] > len(LexicalFeatureExtractor.FEATURE_NAMES)
    assert np.all(matriks.toarray() >= 0.0)
