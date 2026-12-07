import json
import time

from ml.predictor import predict_batch, predict_title


def test_predict_clickbait_headline():
    judul = "7 Potret Rumah Baru Artis Ini Ternyata Bikin Kaget, Nomor 3 Mewah Banget!"
    hasil = predict_title(judul)

    assert hasil["label"] == "clickbait"
    assert 50.0 <= hasil["clickbait_score"] <= 100.0
    assert hasil["risk_category"] in {"Clickbait Ringan", "Clickbait Tinggi"}
    assert "ternyata" in hasil["trigger_words"]
    assert "bikin kaget" in hasil["trigger_words"]
    assert "nomor 3" in hasil["trigger_words"]
    assert hasil["body_similarity"] is None
    assert 0.0 <= hasil["pattern_similarity"] <= 1.0
    assert hasil["inference_time_ms"] < 500.0
    # Pastikan 100% siap serialisasi JSON
    assert isinstance(json.dumps(hasil, ensure_ascii=False), str)


def test_predict_informative_headline():
    judul = "Bank Indonesia Mempertahankan Suku Bunga Acuan pada Rapat Dewan Gubernur"
    hasil = predict_title(judul)

    assert hasil["label"] == "non-clickbait"
    assert 0.0 <= hasil["clickbait_score"] < 50.0
    assert hasil["risk_category"] == "Informatif"
    assert hasil["trigger_words"] == []
    assert hasil["body_similarity"] is None
    assert 0.0 <= hasil["pattern_similarity"] <= 1.0
    assert hasil["inference_time_ms"] < 500.0


def test_body_similarity_relevant_vs_unrelated():
    judul = "Pemerintah Resmi Menetapkan Tarif Baru Jalan Tol Trans Jawa Pekan Ini"
    isi_relevan = (
        "Kementerian Pekerjaan Umum dan pemerintah resmi menetapkan penyesuaian tarif baru "
        "untuk ruas jalan Tol Trans Jawa yang mulai berlaku pada pekan ini bagi kendaraan golongan satu."
    )
    isi_melenceng = (
        "Resep membuat kue bolu kukus cokelat lembut tanpa mixer yang cocok disajikan "
        "sebagai camilan manis bersama keluarga saat akhir pekan."
    )

    hasil_relevan = predict_title(judul, body=isi_relevan)
    hasil_melenceng = predict_title(judul, body=isi_melenceng)

    assert hasil_relevan["body_similarity"] is not None
    assert hasil_melenceng["body_similarity"] is not None
    assert 0.0 <= hasil_relevan["body_similarity"] <= 1.0
    assert 0.0 <= hasil_melenceng["body_similarity"] <= 1.0
    assert hasil_relevan["body_similarity"] > hasil_melenceng["body_similarity"]
    assert hasil_relevan["inference_time_ms"] < 500.0


def test_predict_batch_vectorized_latency():
    sampel_10 = [
        "TERUNGKAP! Begini Kronologi Kejadian Viral yang Bikin Heboh Warga!",
        "Kementerian Keuangan Melaporkan Realisasi Anggaran Pendapatan dan Belanja Negara",
        "5 Fakta Mengejutkan Sosok Pengusaha Muda Ini, Nomor 3 Bikin Melongo!",
        "Timnas Indonesia Berhasil Mengalahkan Lawannya Dua Gol Tanpa Balas",
        "Waduh! Gara-Gara Hal Sepele Ini Artis Terkenal Itu Banjir Komentar",
        "Badan Meteorologi Memprakirakan Hujan Lebat di Wilayah Sumatera Utara",
        "Intip Potret Liburan Selebritas Ini yang Bikin Netizen Penasaran!",
        "Harga Beras di Pasar Induk Cipinang Tercatat Stabil Awal Bulan Ini",
        "Tak Disangka, Ternyata Ini Alasan Pelatih Mengganti Penjaga Gawang!",
        "Dewan Perwakilan Rakyat Menggelar Rapat Paripurna Pembahasan Undang-Undang",
    ]
    batch_100 = sampel_10 * 10

    # Warm-up satu kali pemuatan artefak
    predict_title(sampel_10[0])

    t0 = time.perf_counter()
    hasil_batch = predict_batch(batch_100)
    durasi_total_ms = (time.perf_counter() - t0) * 1000.0

    assert len(hasil_batch) == 100
    assert hasil_batch[0]["label"] == "clickbait"
    assert hasil_batch[1]["label"] == "non-clickbait"
    assert all(item["inference_time_ms"] < 500.0 for item in hasil_batch)
    assert durasi_total_ms < 2000.0
