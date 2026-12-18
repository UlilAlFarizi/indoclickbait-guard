import re
import socket
import time
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_indoclickbait.db"
    monkeypatch.setenv("INDOCLICKBAIT_DB_PATH", str(db_file))
    from backend.main import app

    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint_returns_ready_contract(client: TestClient):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"
    assert body["model_loaded"] is True
    assert body["model_name"] == "Logistic Regression (all_agree)"
    assert body["pattern_memory_count"] == 3313
    assert body["database_status"] == "connected"
    assert ISO_UTC_RE.match(body["timestamp"])


def test_health_returns_503_when_database_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Arahkan path DB ke direktori (bukan file) agar sqlite3 gagal membuka koneksi
    invalid_db_dir = tmp_path / "folder_bukan_file_db"
    invalid_db_dir.mkdir()
    from backend import main as backend_main

    monkeypatch.setenv("INDOCLICKBAIT_DB_PATH", str(invalid_db_dir))
    with TestClient(backend_main.app, raise_server_exceptions=False) as broken_client:
        resp = broken_client.get("/api/v1/health")

    assert resp.status_code == 503
    err = resp.json()["error"]
    assert err["code"] == "SERVICE_UNAVAILABLE"
    assert isinstance(err["message"], str) and len(err["message"]) > 0


def test_health_returns_503_when_ml_artifacts_missing(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from backend import main as backend_main

    monkeypatch.setattr(backend_main, "MODEL_ARTIFACT_PATH", tmp_path / "missing_model.joblib")
    resp = client.get("/api/v1/health")
    assert resp.status_code == 503
    err = resp.json()["error"]
    assert err["code"] == "SERVICE_UNAVAILABLE"


def test_unknown_route_returns_standard_404_error(client: TestClient):
    resp = client.get("/api/v1/endpoint-tidak-terdaftar")
    assert resp.status_code == 404
    body = resp.json()
    assert set(body.keys()) == {"error"}
    assert body["error"]["code"] == "NOT_FOUND"
    assert isinstance(body["error"]["message"], str)


def test_cors_allows_frontend_dev_origins(client: TestClient):
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        resp = client.options(
            "/api/v1/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == origin


def test_predict_direct_clickbait_and_saves_history(client: TestClient):
    payload = {
        "title": "  Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!  ",
        "body": (
            "Timnas Indonesia meraih kemenangan tiga gol tanpa balas berkat strategi "
            "pressing tinggi dan kedisiplinan lini pertahanan sejak babak pertama."
        ),
    }
    t0 = time.perf_counter()
    resp = client.post("/api/v1/predict", json=payload)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert resp.status_code == 200
    assert elapsed_ms < 500.0
    body = resp.json()
    assert body["id"] >= 1
    assert body["source_type"] == "direct"
    assert (
        body["title"]
        == "Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!"
    )
    assert body["label"] == "clickbait"
    assert 50.0 <= body["clickbait_score"] <= 100.0
    assert body["risk_category"] in ("Clickbait Ringan", "Clickbait Tinggi")
    assert "ternyata" in body["trigger_words"]
    assert "nomor 3" in body["trigger_words"]
    assert "bikin kaget" in body["trigger_words"]
    assert body["body_similarity"] is not None
    assert 0.0 <= body["body_similarity"] <= 1.0
    assert 0.0 <= body["pattern_similarity"] <= 1.0
    assert body["inference_time_ms"] < 500.0
    assert ISO_UTC_RE.match(body["created_at"])

    hist = client.get("/api/v1/history").json()
    assert hist["pagination"]["total_items"] == 1
    assert hist["data"][0]["id"] == body["id"]
    assert hist["data"][0]["source_type"] == "direct"
    assert hist["data"][0]["source_url"] is None
    assert hist["data"][0]["source_domain"] is None


def test_predict_normalizes_empty_body_to_null(client: TestClient):
    resp = client.post(
        "/api/v1/predict",
        json={
            "title": "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
            "body": "   ",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["label"] == "non-clickbait"
    assert body["risk_category"] == "Informatif"
    assert body["body_similarity"] is None


def test_predict_validation_errors_and_malformed_json(client: TestClient):
    short_resp = client.post("/api/v1/predict", json={"title": "  ab  "})
    assert short_resp.status_code == 422
    short_err = short_resp.json()["error"]
    assert short_err["code"] == "VALIDATION_ERROR"
    assert any(item["field"] == "title" for item in short_err["details"])

    long_resp = client.post("/api/v1/predict", json={"title": "A" * 501})
    assert long_resp.status_code == 422
    assert long_resp.json()["error"]["code"] == "VALIDATION_ERROR"

    malformed_resp = client.post(
        "/api/v1/predict",
        content="{judul_rusak",
        headers={"Content-Type": "application/json"},
    )
    assert malformed_resp.status_code == 400
    assert malformed_resp.json()["error"]["code"] == "BAD_REQUEST"


def test_predict_batch_vectorized_summary_and_optional_history(client: TestClient):
    titles = [
        "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
        "Waduh! Begini Potret Terbaru Rumah Mewah Artis Ini yang Bikin Melongo!",
    ]
    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/predict-batch",
        json={"titles": titles, "save_history": False},
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert resp.status_code == 200
    assert elapsed_ms < 500.0
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["items"][0]["index"] == 0
    assert body["items"][0]["label"] == "non-clickbait"
    assert body["items"][1]["index"] == 1
    assert body["items"][1]["label"] == "clickbait"

    summary = body["summary"]
    assert summary["total_items"] == 2
    assert summary["clickbait_count"] == 1
    assert summary["non_clickbait_count"] == 1
    assert summary["clickbait_ratio"] == 0.5
    assert 0.0 <= summary["average_clickbait_score"] <= 100.0
    assert summary["total_inference_time_ms"] < 500.0

    # save_history=False tidak boleh menulis ke SQLite
    assert client.get("/api/v1/history").json()["pagination"]["total_items"] == 0

    # save_history=True wajib menulis semua item ke SQLite dengan source_type="batch"
    resp_saved = client.post(
        "/api/v1/predict-batch",
        json={"titles": titles, "save_history": True},
    )
    assert resp_saved.status_code == 200
    hist = client.get("/api/v1/history?source_type=batch").json()
    assert hist["pagination"]["total_items"] == 2

    # Validasi batas array 1..100
    assert client.post("/api/v1/predict-batch", json={"titles": []}).status_code == 422
    assert (
        client.post(
            "/api/v1/predict-batch",
            json={"titles": ["Judul Berita Valid Nasional"] * 101},
        ).status_code
        == 422
    )


def test_history_pagination_ordering_and_filters(client: TestClient):
    empty = client.get("/api/v1/history").json()
    assert empty["data"] == []
    assert empty["pagination"] == {
        "page": 1,
        "page_size": 20,
        "total_items": 0,
        "total_pages": 0,
        "has_next": False,
        "has_prev": False,
    }

    samples = [
        "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
        "Kementerian Keuangan Laporkan Realisasi Anggaran Pendapatan Negara",
        "Ternyata Ini Rahasia Rumah Mewah Artis Itu, Nomor 3 Bikin Kaget!",
    ]
    created_ids = [
        client.post("/api/v1/predict", json={"title": s}).json()["id"] for s in samples
    ]

    page1 = client.get("/api/v1/history?page=1&page_size=2").json()
    assert len(page1["data"]) == 2
    # Urutan terbaru lebih dulu (id DESC saat timestamp sama)
    assert page1["data"][0]["id"] == created_ids[2]
    assert page1["data"][1]["id"] == created_ids[1]
    assert page1["pagination"] == {
        "page": 1,
        "page_size": 2,
        "total_items": 3,
        "total_pages": 2,
        "has_next": True,
        "has_prev": False,
    }

    page2 = client.get("/api/v1/history?page=2&page_size=2").json()
    assert len(page2["data"]) == 1
    assert page2["data"][0]["id"] == created_ids[0]
    assert page2["pagination"]["has_next"] is False
    assert page2["pagination"]["has_prev"] is True

    only_cb = client.get("/api/v1/history?label=clickbait").json()
    assert only_cb["pagination"]["total_items"] == 1
    assert only_cb["data"][0]["label"] == "clickbait"

    only_info = client.get("/api/v1/history?risk_category=Informatif").json()
    assert only_info["pagination"]["total_items"] == 2

    searched = client.get("/api/v1/history?q=suku%20bunga").json()
    assert searched["pagination"]["total_items"] == 1
    assert "Suku Bunga" in searched["data"][0]["title"]


class _FakeHTTPResponse:
    def __init__(
        self,
        status_code: int = 200,
        body_bytes: bytes = b"",
        headers: dict[str, str] | None = None,
        encoding: str = "utf-8",
    ) -> None:
        self.status_code = status_code
        self._body_bytes = body_bytes
        self.headers = headers or {"Content-Type": "text/html; charset=utf-8"}
        self.encoding = encoding
        self.apparent_encoding = encoding

    def iter_content(self, chunk_size: int = 16384):
        for idx in range(0, len(self._body_bytes), chunk_size):
            yield self._body_bytes[idx : idx + chunk_size]

    def close(self) -> None:
        return None


def _stub_public_dns(monkeypatch: pytest.MonkeyPatch, ip: str = "93.184.216.34") -> None:
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port or 80))]

    monkeypatch.setattr("socket.getaddrinfo", fake_getaddrinfo)


def test_predict_url_rejects_ssrf_targets(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    blocked_urls = [
        "ftp://kompas.com/berita.html",
        "file:///C:/Windows/win.ini",
        "http://localhost:8000/api/v1/health",
        "http://127.0.0.1:8000/rahasia",
        "http://10.0.0.5/jaringan-internal",
        "http://172.16.10.2/panel-internal",
        "http://192.168.1.1/perangkat-lokal",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/lokal",
        "http://intranet-lokal/berita",
    ]
    for bad_url in blocked_urls:
        resp = client.post("/api/v1/predict-url", json={"url": bad_url})
        assert resp.status_code == 422, f"URL seharusnya ditolak: {bad_url}"
        assert resp.json()["error"]["code"] == "UNSUPPORTED_URL"

    # Domain publik yang ternyata resolve ke IP privat (DNS rebinding / SSRF)
    _stub_public_dns(monkeypatch, ip="192.168.10.25")
    dns_ssrf_resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://portal-samaran.co.id/read/berita-hari-ini"},
    )
    assert dns_ssrf_resp.status_code == 422
    assert dns_ssrf_resp.json()["error"]["code"] == "UNSUPPORTED_URL"


def test_predict_url_blocks_ssrf_via_http_redirect(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")

    def fake_get(url, **kwargs):
        return _FakeHTTPResponse(
            status_code=302,
            headers={"Location": "http://127.0.0.1:8000/api/v1/health"},
        )

    monkeypatch.setattr("requests.get", fake_get)
    resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://portal-publik.co.id/artikel-redirect"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "UNSUPPORTED_URL"


def test_predict_url_timeout_8s_and_upstream_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")
    captured_timeouts: list[float] = []

    def fake_timeout_get(url, **kwargs):
        captured_timeouts.append(kwargs.get("timeout"))
        raise requests.Timeout("Waktu tunggu unduhan habis")

    monkeypatch.setattr("requests.get", fake_timeout_get)
    timeout_resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://nasional.kompas.com/read/lambat"},
    )
    assert timeout_resp.status_code == 504
    assert timeout_resp.json()["error"]["code"] == "UPSTREAM_TIMEOUT"
    assert captured_timeouts == [8.0]

    def fake_500_get(url, **kwargs):
        return _FakeHTTPResponse(status_code=503, body_bytes=b"Kesalahan layanan portal berita")

    monkeypatch.setattr("requests.get", fake_500_get)
    err_resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://nasional.kompas.com/read/gagal"},
    )
    assert err_resp.status_code == 502
    assert err_resp.json()["error"]["code"] == "UPSTREAM_FETCH_ERROR"


def test_predict_url_extraction_failed_when_title_missing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")
    html_tanpa_judul = b"<html><head><title>RI</title></head><body><p>Isi pendek</p></body></html>"
    monkeypatch.setattr(
        "requests.get",
        lambda url, **kwargs: _FakeHTTPResponse(200, html_tanpa_judul),
    )
    resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://nasional.kompas.com/read/tanpa-judul"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "EXTRACTION_FAILED"


def test_predict_url_success_sanitizes_broken_entities_and_saves_history(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")
    sample_html = """
    <html>
      <head>
        <meta property="og:title" content="Pemerintah&amp;nbsp;Tetapkan amp;nbsp; Aturan &amp;quot;Baru&amp;quot; Subsidi Energi 2027" />
      </head>
      <body>
        <nav><p>Menu Navigasi Portal</p></nav>
        <article>
          <p>Pemerintah resmi menetapkan skema baru penyaluran subsidi energi tepat sasaran mulai Januari 2027 mendatang bagi masyarakat berpenghasilan rendah di seluruh wilayah Indonesia.</p>
          <p>Kebijakan subsidiamp;nbsp;energi ini disusun bersama Kementerian Keuangan dan Kementerian ESDM untuk menjaga daya beli rumah tangga serta stabilitas fiskal nasional sepanjang tahun anggaran baru.</p>
        </article>
      </body>
    </html>
    """.encode("utf-8")

    monkeypatch.setattr(
        "requests.get",
        lambda url, **kwargs: _FakeHTTPResponse(200, sample_html),
    )

    target_url = "https://Nasional.Kompas.com:443/read/2026/12/07/14000011/pemerintah-tetapkan-aturan-baru-subsidi-energi-2027"
    t0 = time.perf_counter()
    resp = client.post("/api/v1/predict-url", json={"url": target_url})
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert resp.status_code == 200
    assert elapsed_ms < 500.0
    body = resp.json()
    assert body["source_type"] == "url"
    assert body["source_url"] == target_url
    assert body["source_domain"] == "nasional.kompas.com"
    assert body["title"] == 'Pemerintah Tetapkan Aturan "Baru" Subsidi Energi 2027'
    assert "nbsp" not in body["title"].lower()
    assert body["body_excerpt"] is not None
    assert len(body["body_excerpt"]) <= 280
    assert "nbsp" not in body["body_excerpt"].lower()
    assert body["label"] == "non-clickbait"
    assert body["risk_category"] == "Informatif"
    assert body["body_similarity"] is not None
    assert 0.0 <= body["body_similarity"] <= 1.0
    assert body["inference_time_ms"] < 500.0
    assert body["scrape_time_ms"] >= 0.0
    assert ISO_UTC_RE.match(body["created_at"])

    # Pastikan tersimpan di history & dapat dicari melalui source_domain
    hist = client.get("/api/v1/history?q=kompas.com").json()
    assert hist["pagination"]["total_items"] == 1
    assert hist["data"][0]["source_domain"] == "nasional.kompas.com"


def test_predict_url_without_article_body_sets_null_excerpt_and_similarity(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")
    html_judul_saja = """
    <html>
      <head><title>Ternyata Ini 7 Rahasia Artis Terkenal yang Bikin Kaget Netizen!</title></head>
      <body><div><span>Galeri Foto</span></div></body>
    </html>
    """.encode("utf-8")

    monkeypatch.setattr(
        "requests.get",
        lambda url, **kwargs: _FakeHTTPResponse(200, html_judul_saja),
    )

    resp = client.post(
        "/api/v1/predict-url",
        json={"url": "https://hiburan.portalberita.id/galeri/rahasia-artis"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["label"] == "clickbait"
    assert body["body_excerpt"] is None
    assert body["body_similarity"] is None


def test_feedback_creates_record_and_computes_is_correction(client: TestClient):
    pred = client.post(
        "/api/v1/predict",
        json={"title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini"},
    ).json()

    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/feedback",
        json={
            "title": "  Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini  ",
            "predicted": "clickbait",
            "actual": "non-clickbait",
            "analysis_id": pred["id"],
            "notes": "  Kata 'begini' dipakai pada konteks penjelasan resmi BMKG yang informatif.  ",
        },
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert resp.status_code == 201
    assert elapsed_ms < 500.0
    body = resp.json()
    assert body["id"] >= 1
    assert body["analysis_id"] == pred["id"]
    assert body["title"] == "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini"
    assert body["predicted"] == "clickbait"
    assert body["actual"] == "non-clickbait"
    assert body["is_correction"] is True
    assert (
        body["notes"]
        == "Kata 'begini' dipakai pada konteks penjelasan resmi BMKG yang informatif."
    )
    assert ISO_UTC_RE.match(body["created_at"])

    confirm_resp = client.post(
        "/api/v1/feedback",
        json={
            "title": "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
            "predicted": "non-clickbait",
            "actual": "non-clickbait",
        },
    )
    assert confirm_resp.status_code == 201
    confirm_body = confirm_resp.json()
    assert confirm_body["analysis_id"] is None
    assert confirm_body["is_correction"] is False
    assert confirm_body["notes"] is None


def test_feedback_returns_404_when_analysis_id_not_found(client: TestClient):
    resp = client.post(
        "/api/v1/feedback",
        json={
            "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
            "predicted": "clickbait",
            "actual": "non-clickbait",
            "analysis_id": 99999,
        },
    )
    assert resp.status_code == 404
    err = resp.json()["error"]
    assert err["code"] == "NOT_FOUND"
    assert "99999" in err["message"]


def test_feedback_idempotency_replay_and_payload_mismatch(client: TestClient):
    payload = {
        "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
        "predicted": "clickbait",
        "actual": "non-clickbait",
        "notes": "Judul resmi instansi pemerintah.",
    }
    headers = {"Idempotency-Key": "idem-feedback-bmkg-001"}

    first_resp = client.post("/api/v1/feedback", json=payload, headers=headers)
    assert first_resp.status_code == 201
    assert first_resp.headers.get("Idempotent-Replayed") is None
    first_body = first_resp.json()

    replay_resp = client.post("/api/v1/feedback", json=payload, headers=headers)
    assert replay_resp.status_code == 201
    assert replay_resp.headers.get("Idempotent-Replayed") == "true"
    assert replay_resp.json() == first_body

    # Key sama tetapi payload berbeda -> 422 IDEMPOTENCY_KEY_REUSED
    different_payload = {**payload, "actual": "clickbait"}
    reused_resp = client.post(
        "/api/v1/feedback",
        json=different_payload,
        headers=headers,
    )
    assert reused_resp.status_code == 422
    assert reused_resp.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"

    # Key melebihi batas 128 karakter -> 422 VALIDATION_ERROR
    too_long_resp = client.post(
        "/api/v1/feedback",
        json=payload,
        headers={"Idempotency-Key": "k" * 129},
    )
    assert too_long_resp.status_code == 422
    assert too_long_resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_feedback_idempotency_in_flight_returns_409_conflict(client: TestClient):
    from backend.database import compute_feedback_hash, get_connection, utc_now_iso

    payload = {
        "title": "Ternyata Ini Rahasia Timnas Indonesia Menang Telak!",
        "predicted": "clickbait",
        "actual": "clickbait",
        "analysis_id": None,
        "notes": None,
    }
    idem_key = "idem-inflight-concurrent-777"
    req_hash = compute_feedback_hash(payload)

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO idempotency_keys (
                idempotency_key, request_hash, status, response_json, created_at
            )
            VALUES (?, ?, 'in_progress', NULL, ?)
            """,
            (idem_key, req_hash, utc_now_iso()),
        )
        conn.commit()

    conflict_resp = client.post(
        "/api/v1/feedback",
        json=payload,
        headers={"Idempotency-Key": idem_key},
    )
    assert conflict_resp.status_code == 409
    assert conflict_resp.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_feedback_failed_404_releases_idempotency_key(client: TestClient):
    idem_key = "idem-release-on-404"
    bad_resp = client.post(
        "/api/v1/feedback",
        json={
            "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
            "predicted": "clickbait",
            "actual": "non-clickbait",
            "analysis_id": 88888,
        },
        headers={"Idempotency-Key": idem_key},
    )
    assert bad_resp.status_code == 404

    retry_valid_resp = client.post(
        "/api/v1/feedback",
        json={
            "title": "Begini Penjelasan BMKG soal Cuaca Panas di Jawa Timur Pekan Ini",
            "predicted": "clickbait",
            "actual": "non-clickbait",
            "analysis_id": None,
        },
        headers={"Idempotency-Key": idem_key},
    )
    assert retry_valid_resp.status_code == 201


def test_all_six_endpoints_latency_under_500ms(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    _stub_public_dns(monkeypatch, ip="93.184.216.34")
    html_artikel = """
    <html>
      <head><meta property="og:title" content="Bank Indonesia Pertahankan Suku Bunga Acuan Nasional" /></head>
      <body>
        <article>
          <p>Bank Indonesia memutuskan untuk mempertahankan suku bunga acuan demi menjaga stabilitas nilai tukar rupiah dan mengendalikan inflasi domestik.</p>
        </article>
      </body>
    </html>
    """.encode("utf-8")
    monkeypatch.setattr(
        "requests.get",
        lambda url, **kwargs: _FakeHTTPResponse(200, html_artikel),
    )

    # 1. GET /api/v1/health
    t0 = time.perf_counter()
    r_health = client.get("/api/v1/health")
    ms_health = (time.perf_counter() - t0) * 1000.0
    assert r_health.status_code == 200 and ms_health < 500.0

    # 2. POST /api/v1/predict
    t0 = time.perf_counter()
    r_pred = client.post(
        "/api/v1/predict",
        json={"title": "Ternyata Ini 5 Fakta Unik yang Bikin Netizen Melongo, Nomor 3 Mengejutkan!"},
    )
    ms_pred = (time.perf_counter() - t0) * 1000.0
    assert r_pred.status_code == 200 and ms_pred < 500.0

    # 3. POST /api/v1/predict-url
    t0 = time.perf_counter()
    r_url = client.post(
        "/api/v1/predict-url",
        json={"url": "https://ekonomi.kompas.com/read/2026/12/07/suku-bunga"},
    )
    ms_url = (time.perf_counter() - t0) * 1000.0
    assert r_url.status_code == 200 and ms_url < 500.0

    # 4. POST /api/v1/predict-batch (10, 50, dan 100 judul)
    base_10 = [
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
    for size in (10, 50, 100):
        t0 = time.perf_counter()
        r_batch = client.post(
            "/api/v1/predict-batch",
            json={"titles": base_10 * (size // 10), "save_history": False},
        )
        ms_batch = (time.perf_counter() - t0) * 1000.0
        assert r_batch.status_code == 200 and ms_batch < 500.0

    # 5. POST /api/v1/feedback
    t0 = time.perf_counter()
    r_fb = client.post(
        "/api/v1/feedback",
        json={
            "title": "Bank Indonesia Pertahankan Suku Bunga Acuan Nasional",
            "predicted": "non-clickbait",
            "actual": "non-clickbait",
            "analysis_id": r_pred.json()["id"],
        },
        headers={"Idempotency-Key": "idem-latency-benchmark"},
    )
    ms_fb = (time.perf_counter() - t0) * 1000.0
    assert r_fb.status_code == 201 and ms_fb < 500.0

    # 6. GET /api/v1/history
    t0 = time.perf_counter()
    r_hist = client.get("/api/v1/history?page=1&page_size=20")
    ms_hist = (time.perf_counter() - t0) * 1000.0
    assert r_hist.status_code == 200 and ms_hist < 500.0


def test_auth_requires_valid_api_key_when_enabled_and_exempts_health(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("REQUIRE_API_KEY", "true")

    # /api/v1/health dan /openapi.json tetap terbuka tanpa X-API-Key
    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    security_schemes = openapi_resp.json().get("components", {}).get("securitySchemes", {})
    assert any(scheme.get("name") == "X-API-Key" for scheme in security_schemes.values())

    # Tanpa header X-API-Key -> 401 UNAUTHORIZED_API_KEY + header CORS tetap terpasang
    missing_resp = client.post(
        "/api/v1/predict",
        json={"title": "Bank Indonesia Pertahankan Suku Bunga Acuan Nasional"},
        headers={"Origin": "http://localhost:5173"},
    )
    assert missing_resp.status_code == 401
    assert missing_resp.headers.get("access-control-allow-origin") == "http://localhost:5173"
    missing_body = missing_resp.json()
    assert set(missing_body.keys()) == {"error"}
    assert missing_body["error"]["code"] == "UNAUTHORIZED_API_KEY"
    assert isinstance(missing_body["error"]["message"], str)

    # Header X-API-Key kosong, palsu, spoofing tier, atau byte latin-1 non-ASCII -> 401
    for bad_key in ("   ", "kunci_palsu_2026", "icg_free_demo_2026:pro", b"kunci-\xe9-latin1"):
        invalid_resp = client.get(
            "/api/v1/history",
            headers={"X-API-Key": bad_key},
        )
        assert invalid_resp.status_code == 401
        assert invalid_resp.json()["error"]["code"] == "UNAUTHORIZED_API_KEY"


def test_auth_free_tier_allows_single_predict_and_blocks_batch_with_403(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("REQUIRE_API_KEY", "true")
    free_headers = {
        "X-API-Key": "icg_free_demo_2026",
        "Origin": "http://localhost:5173",
    }

    ok_resp = client.post(
        "/api/v1/predict",
        json={"title": "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen"},
        headers=free_headers,
    )
    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("X-RateLimit-Tier") == "free"
    assert ok_resp.headers.get("X-RateLimit-Limit") == "10"
    assert ok_resp.headers.get("X-RateLimit-Remaining") == "9"

    batch_resp = client.post(
        "/api/v1/predict-batch",
        json={"titles": ["Bank Indonesia Pertahankan Suku Bunga Acuan Nasional"]},
        headers=free_headers,
    )
    assert batch_resp.status_code == 403
    assert batch_resp.headers.get("access-control-allow-origin") == "http://localhost:5173"
    batch_err = batch_resp.json()
    assert set(batch_err.keys()) == {"error"}
    assert batch_err["error"]["code"] == "TIER_UPGRADE_REQUIRED"


def test_auth_pro_tier_allows_predict_batch_with_120_quota(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("REQUIRE_API_KEY", "true")
    pro_headers = {"X-API-Key": "icg_pro_redaksi_2026"}

    batch_resp = client.post(
        "/api/v1/predict-batch",
        json={
            "titles": [
                "Bank Indonesia Pertahankan Suku Bunga Acuan di Level 5,75 Persen",
                "Ternyata Ini Rahasia Timnas Indonesia Menang Telak, Nomor 3 Bikin Kaget!",
            ],
            "save_history": False,
        },
        headers=pro_headers,
    )
    assert batch_resp.status_code == 200
    assert len(batch_resp.json()["items"]) == 2
    assert batch_resp.headers.get("X-RateLimit-Tier") == "pro"
    assert batch_resp.headers.get("X-RateLimit-Limit") == "120"
    assert batch_resp.headers.get("X-RateLimit-Remaining") == "119"


def test_auth_sliding_window_rate_limit_returns_429_and_headers(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("REQUIRE_API_KEY", "true")
    free_headers = {
        "X-API-Key": "icg_free_demo_2026",
        "Origin": "http://127.0.0.1:5173",
    }

    for expected_remaining in range(9, -1, -1):
        resp = client.get("/api/v1/history", headers=free_headers)
        assert resp.status_code == 200
        assert resp.headers.get("X-RateLimit-Remaining") == str(expected_remaining)

    limited_resp = client.get("/api/v1/history", headers=free_headers)
    assert limited_resp.status_code == 429
    assert limited_resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    assert limited_resp.headers.get("X-RateLimit-Tier") == "free"
    assert limited_resp.headers.get("X-RateLimit-Limit") == "10"
    assert limited_resp.headers.get("X-RateLimit-Remaining") == "0"
    retry_after = limited_resp.headers.get("Retry-After")
    assert retry_after is not None and int(retry_after) >= 1

    err_body = limited_resp.json()
    assert set(err_body.keys()) == {"error"}
    assert err_body["error"]["code"] == "RATE_LIMIT_EXCEEDED"





def _epoch_history_payload() -> dict:
    return {
        "generated_at": "2026-12-16T01:00:00Z",
        "config": {"model": "SGDClassifier(loss=log_loss)", "num_epochs": 2, "batch_size": 256},
        "best_epoch": 2,
        "best_epoch_metric": "val_f1",
        "history": [
            {
                "epoch": number,
                "train_loss": 0.4 - 0.05 * number,
                "val_loss": 0.5 - 0.04 * number,
                "train_accuracy": 0.80 + 0.02 * number,
                "val_accuracy": 0.78 + 0.01 * number,
                "val_precision": 0.80,
                "val_recall": 0.70,
                "val_f1": 0.70 + 0.02 * number,
                "epoch_time_ms": 55.5,
            }
            for number in (1, 2)
        ],
    }


def test_training_epochs_returns_404_when_history_missing(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.main as backend_main

    monkeypatch.setattr(backend_main, "EPOCH_HISTORY_PATH", tmp_path / "belum_ada.json")
    resp = client.get("/api/v1/training-epochs")
    assert resp.status_code == 404
    err_body = resp.json()
    assert set(err_body.keys()) == {"error"}
    assert err_body["error"]["code"] == "NOT_FOUND"
    assert "train_epoch_monitor.py" in err_body["error"]["message"]


def test_training_epochs_returns_history_contract(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import json

    import backend.main as backend_main

    history_file = tmp_path / "epoch_training_history.json"
    history_file.write_text(json.dumps(_epoch_history_payload()), encoding="utf-8")
    monkeypatch.setattr(backend_main, "EPOCH_HISTORY_PATH", history_file)

    resp = client.get("/api/v1/training-epochs")
    assert resp.status_code == 200
    body = resp.json()
    assert body["best_epoch"] == 2
    assert body["best_epoch_metric"] == "val_f1"
    assert [row["epoch"] for row in body["history"]] == [1, 2]
    assert set(body["history"][0].keys()) == {
        "epoch", "train_loss", "val_loss", "train_accuracy", "val_accuracy",
        "val_precision", "val_recall", "val_f1", "epoch_time_ms",
    }


def test_training_epochs_returns_503_when_history_corrupt(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.main as backend_main

    history_file = tmp_path / "epoch_training_history.json"
    history_file.write_text("{bukan json valid", encoding="utf-8")
    monkeypatch.setattr(backend_main, "EPOCH_HISTORY_PATH", history_file)

    resp = client.get("/api/v1/training-epochs")
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_inspect_preprocessing_returns_real_stages(client: TestClient):
    title = "Ternyata Ini Rahasia Timnas Menang Telak, Nomor 3 Bikin Kaget!"
    resp = client.post("/api/v1/inspect-preprocessing", json={"title": f"  {title}  "})
    assert resp.status_code == 200
    body = resp.json()
    assert body["raw_title"] == title
    assert list(body["lexical_features"].keys()) == [
        "jumlah_seru", "jumlah_tanya", "rasio_all_caps", "panjang_karakter",
        "jumlah_kata", "diawali_angka", "skor_kata_pemicu",
    ]
    assert body["lexical_features"]["jumlah_seru"] == 1.0
    assert body["lexical_features"]["skor_kata_pemicu"] == float(len(body["trigger_words"]))
    assert "ternyata" in body["trigger_words"]
    tokens = body["cleaned_stemmed_text"].split()
    assert "ini" in tokens  # kata penunjuk tidak dibuang sebagai stopword
    assert "nyata" in tokens  # hasil stemming PySastrawi atas "ternyata"
    summary = body["hybrid_summary"]
    assert summary["lexical_dim"] == 7
    assert summary["token_count"] == len(tokens)
    assert summary["word_ngram_unique"] >= summary["token_count"] > 0
    assert summary["char_ngram_unique"] > 0
    assert summary["estimated_nonzero_features"] == (
        7 + summary["word_ngram_unique"] + summary["char_ngram_unique"]
    )


def test_inspect_preprocessing_rejects_short_or_missing_title(client: TestClient):
    short = client.post("/api/v1/inspect-preprocessing", json={"title": " ab "})
    assert short.status_code == 422
    assert short.json()["error"]["code"] == "VALIDATION_ERROR"
    missing = client.post("/api/v1/inspect-preprocessing", json={})
    assert missing.status_code == 422
    assert missing.json()["error"]["details"][0]["field"] == "title"


def _write_evaluation_artifacts(artifacts_dir: Path, reports_dir: Path) -> None:
    import json

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (artifacts_dir / "metrics_summary.json").write_text(
        json.dumps({"best_model": "Logistic Regression", "production_scenario": "all_agree"}),
        encoding="utf-8",
    )
    (artifacts_dir / "bab4_evaluation_report.json").write_text(
        json.dumps({"oof_metrics": {"accuracy": 0.9173}}), encoding="utf-8"
    )
    (artifacts_dir / "bab4_temporal_2026_report.json").write_text(
        json.dumps({"total_samples": 50, "metrics": {"accuracy": 0.84}}), encoding="utf-8"
    )
    header = "error_type,rank,fold,title,actual_label,predicted_label,clickbait_score_pct,trigger_words\n"
    rows = [
        f'False Positive,{n},1,"Judul positif palsu {n}",non-clickbait,clickbait,9{n}.10,"ternyata, begini"\n'
        for n in range(1, 8)
    ] + [
        f'False Negative,{n},2,"Judul negatif palsu {n}",clickbait,non-clickbait,1{n}.20,\n'
        for n in range(1, 8)
    ]
    (artifacts_dir / "bab4_misclassified_samples.csv").write_text(header + "".join(rows), encoding="utf-8")
    (artifacts_dir / "bab4_confusion_matrix.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>',
        encoding="utf-8",
    )
    (reports_dir / "benchmark_latency.json").write_text(
        json.dumps({"sla_target_ms": 500.0, "environment": {"processor": "rahasia"}, "predict_batch_scalability": []}),
        encoding="utf-8",
    )


def _point_evaluation_paths(monkeypatch: pytest.MonkeyPatch, artifacts_dir: Path, reports_dir: Path) -> None:
    import backend.evaluation as evaluation

    monkeypatch.setattr(evaluation, "ARTIFACTS_DIR", artifacts_dir)
    monkeypatch.setattr(evaluation, "REPORTS_DIR", reports_dir)


def test_evaluation_summary_reads_existing_artifacts(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _write_evaluation_artifacts(tmp_path / "artifacts", tmp_path / "reports")
    _point_evaluation_paths(monkeypatch, tmp_path / "artifacts", tmp_path / "reports")

    resp = client.get("/api/v1/evaluation-summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["unavailable"] == {}
    assert body["metrics_summary"]["best_model"] == "Logistic Regression"
    assert body["evaluation_report"]["oof_metrics"]["accuracy"] == 0.9173
    assert body["temporal_2026"]["total_samples"] == 50
    assert body["confusion_matrix_url"] == "/api/v1/evaluation-confusion-matrix"
    samples = body["misclassified_samples"]
    assert 5 <= len(samples) <= 10
    assert {row["error_type"] for row in samples} == {"False Positive", "False Negative"}
    assert samples[0]["trigger_words"] == ["ternyata", "begini"]
    assert samples[0]["clickbait_score_pct"] == 91.1
    assert body["benchmark_latency"]["sla_target_ms"] == 500.0
    assert "environment" not in body["benchmark_latency"]

    svg = client.get("/api/v1/evaluation-confusion-matrix")
    assert svg.status_code == 200
    assert svg.headers["content-type"].startswith("image/svg+xml")
    assert "default-src 'none'" in svg.headers["content-security-policy"]
    assert svg.headers["x-content-type-options"] == "nosniff"
    assert svg.text.startswith("<svg")


def test_evaluation_summary_handles_missing_and_corrupt_files(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    artifacts_dir, reports_dir = tmp_path / "artifacts", tmp_path / "reports"
    artifacts_dir.mkdir()
    (artifacts_dir / "metrics_summary.json").write_text("{bukan json", encoding="utf-8")
    _point_evaluation_paths(monkeypatch, artifacts_dir, reports_dir)

    resp = client.get("/api/v1/evaluation-summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["metrics_summary"] is None
    assert body["evaluation_report"] is None
    assert body["temporal_2026"] is None
    assert body["misclassified_samples"] is None
    assert body["confusion_matrix_url"] is None
    assert body["benchmark_latency"] is None
    assert set(body["unavailable"]) == {
        "metrics_summary", "evaluation_report", "temporal_2026",
        "misclassified_samples", "confusion_matrix", "benchmark_latency",
    }
    assert "tidak dapat dibaca" in body["unavailable"]["metrics_summary"]
    assert "belum tersedia" in body["unavailable"]["benchmark_latency"]

    svg = client.get("/api/v1/evaluation-confusion-matrix")
    assert svg.status_code == 404
    assert svg.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize(
    "query",
    ["epochs=4", "epochs=51", "epochs=abc", "batch_size=0", "batch_size=5000"],
)
def test_training_stream_validates_query_boundaries(client: TestClient, query: str):
    resp = client.get(f"/api/v1/training-epochs/stream?{query}")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.fixture()
def tiny_training_split(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import numpy as np
    from scipy import sparse

    import backend.training_stream as training_stream

    rng = np.random.RandomState(0)
    labels = rng.randint(0, 2, size=120)
    features = sparse.csr_matrix(rng.rand(120, 8) + labels[:, None] * 0.5)
    split = (features[:90], features[90:], labels[:90], labels[90:])
    dataset = tmp_path / "clickid_ready.csv"
    dataset.write_text("title\n", encoding="utf-8")
    monkeypatch.setattr(training_stream, "DATASET_PATH", dataset)
    monkeypatch.setattr(training_stream, "_load_split", lambda: split)
    return training_stream


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    import json

    events = []
    for block in raw.split("\n\n"):
        lines = [ln for ln in block.splitlines() if not ln.startswith(":")]
        if not lines:
            continue
        name = "message"
        payload = None
        for line in lines:
            if line.startswith("event: "):
                name = line.removeprefix("event: ")
            elif line.startswith("data: "):
                payload = json.loads(line.removeprefix("data: "))
        events.append((name, payload))
    return events


def test_training_stream_emits_one_event_per_epoch_then_done(client: TestClient, tiny_training_split):
    resp = client.get("/api/v1/training-epochs/stream?epochs=5&batch_size=32")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert resp.headers["cache-control"] == "no-cache, no-transform"
    assert resp.headers["x-accel-buffering"] == "no"

    events = _parse_sse(resp.text)
    names = [name for name, _ in events]
    assert names[0] == "start" and names[-1] == "done"
    epoch_events = [data for name, data in events if name == "message"]
    assert [row["epoch"] for row in epoch_events] == [1, 2, 3, 4, 5]
    assert set(epoch_events[0]) == {
        "epoch", "train_loss", "val_loss", "train_accuracy", "val_accuracy",
        "val_precision", "val_recall", "val_f1", "epoch_time_ms",
    }
    assert events[0][1]["total_epochs"] == 5
    assert events[0][1]["batch_size"] == 32
    done = events[-1][1]
    assert done["total_epochs"] == 5
    assert 1 <= done["best_epoch"] <= 5
    assert tiny_training_split.TRAINING_LOCK.acquire(blocking=False)
    tiny_training_split.TRAINING_LOCK.release()


def test_training_stream_returns_409_when_lock_is_held(client: TestClient, tiny_training_split):
    assert tiny_training_split.TRAINING_LOCK.acquire(blocking=False)
    try:
        resp = client.get("/api/v1/training-epochs/stream?epochs=5")
    finally:
        tiny_training_split.TRAINING_LOCK.release()
    assert resp.status_code == 409
    err = resp.json()["error"]
    assert err["code"] == "TRAINING_ALREADY_RUNNING"
    assert "simulasi" in err["message"].lower()


def test_training_stream_releases_lock_when_client_disconnects(tiny_training_split):
    stream = tiny_training_split.open_training_stream(epochs=5, batch_size=32)
    assert tiny_training_split.TRAINING_LOCK.locked()
    next(stream)
    stream.close()
    assert not tiny_training_split.TRAINING_LOCK.locked()


def test_training_stream_returns_503_when_dataset_missing(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.training_stream as training_stream

    monkeypatch.setattr(training_stream, "DATASET_PATH", tmp_path / "tidak_ada.csv")
    resp = client.get("/api/v1/training-epochs/stream?epochs=5")
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert not training_stream.TRAINING_LOCK.locked()


def test_close_stream_releases_lock_of_suspended_and_busy_generators(tiny_training_split):
    import threading

    stream = tiny_training_split.open_training_stream(epochs=5, batch_size=32)
    next(stream)
    tiny_training_split.close_stream(stream)
    assert not tiny_training_split.TRAINING_LOCK.locked()

    stream = tiny_training_split.open_training_stream(epochs=5, batch_size=32)
    running, proceed = threading.Event(), threading.Event()
    original_sse = tiny_training_split._sse

    def slow_sse(*args, **kwargs):
        running.set()
        proceed.wait(timeout=5)
        return original_sse(*args, **kwargs)

    tiny_training_split._sse = slow_sse
    try:
        worker = threading.Thread(target=lambda: (next(stream), next(stream)), daemon=True)
        worker.start()
        assert running.wait(timeout=5)  # generator sedang dieksekusi thread lain
        threading.Timer(0.2, proceed.set).start()
        tiny_training_split.close_stream(stream)
        worker.join(timeout=5)
    finally:
        tiny_training_split._sse = original_sse
    assert not tiny_training_split.TRAINING_LOCK.locked()


@pytest.mark.parametrize("query", ["iterations=2", "iterations=21", "iterations=abc"])
def test_benchmark_stream_validates_query_boundaries(client: TestClient, query: str):
    resp = client.get(f"/api/v1/benchmark/stream?{query}")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_benchmark_stream_emits_batch_metrics_and_fallback_corpus(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.benchmark_stream as benchmark_stream

    # Uji fallback otomatis ke daftar judul bawaan saat clickid_ready.csv belum tersedia
    monkeypatch.setattr(benchmark_stream, "DATASET_PATH", tmp_path / "tidak_ada_clickid.csv")
    monkeypatch.setattr(benchmark_stream, "_corpus_cache", None)

    resp = client.get("/api/v1/benchmark/stream?iterations=3")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert resp.headers["cache-control"] == "no-cache, no-transform"
    assert resp.headers["x-accel-buffering"] == "no"

    events = _parse_sse(resp.text)
    names = [name for name, _ in events]
    assert names[0] == "start"
    assert names[-1] == "done"

    start_payload = events[0][1]
    assert start_payload["batch_sizes"] == [1, 5, 10, 25, 50, 100]
    assert start_payload["iterations"] == 3
    assert start_payload["sla_target_ms"] == 500.0
    assert start_payload["complexity"] == {
        "preprocessing": "O(m)",
        "tfidf_transform": "O(m)",
        "linear_classifier": "O(s)",
        "pattern_memory_cosine": "O(k * s), k = 3313",
    }

    rows = [payload for name, payload in events if name == "message"]
    assert [row["batch_size"] for row in rows] == [1, 5, 10, 25, 50, 100]
    assert set(rows[0].keys()) == {
        "batch_size",
        "batch_mean_ms",
        "batch_p95_ms",
        "sequential_mean_ms",
        "cost_per_title_ms",
        "throughput_titles_per_sec",
        "vectorization_speedup",
        "within_sla",
    }
    assert all(row["batch_mean_ms"] > 0 for row in rows)
    assert all(row["throughput_titles_per_sec"] > 0 for row in rows)

    done_payload = events[-1][1]
    assert set(done_payload.keys()) == {
        "max_speedup",
        "batch_100_mean_ms",
        "all_within_sla",
        "total_time_ms",
    }
    assert done_payload["max_speedup"] >= 1.0
    assert done_payload["batch_100_mean_ms"] == rows[-1]["batch_mean_ms"]
    assert isinstance(done_payload["all_within_sla"], bool)
    assert not benchmark_stream.BENCHMARK_LOCK.locked()


def test_benchmark_stream_returns_409_and_releases_on_disconnect(client: TestClient):
    import backend.benchmark_stream as benchmark_stream

    assert benchmark_stream.BENCHMARK_LOCK.acquire(blocking=False)
    try:
        resp = client.get("/api/v1/benchmark/stream?iterations=3")
    finally:
        benchmark_stream.BENCHMARK_LOCK.release()

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "BENCHMARK_ALREADY_RUNNING"

    stream = benchmark_stream.open_benchmark_stream(iterations=3)
    assert benchmark_stream.BENCHMARK_LOCK.locked()
    next(stream)
    benchmark_stream.close_stream(stream)
    assert not benchmark_stream.BENCHMARK_LOCK.locked()


def test_testing_stream_live_parses_pytest_events_and_isolates_db(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    import io

    import backend.testing_stream as testing_stream

    captured: dict[str, object] = {}
    sample_stdout = "\n".join(
        [
            "============================= test session starts =============================",
            "collecting ... collected 9 items / 2 deselected / 7 selected",
            "tests/test_preprocessing.py::test_lexical_features_extracted_from_raw_text PASSED",
            "tests/test_predictor.py::test_predict_clickbait_headline PASSED",
            "tests/test_api.py::test_health_endpoint_returns_ready_contract PASSED",
            "tests/test_api.py::test_predict_url_rejects_ssrf_targets PASSED",
            "tests/test_api.py::test_feedback_idempotency_replay_and_payload_mismatch PASSED",
            "tests/test_api.py::test_auth_requires_valid_api_key_when_enabled_and_exempts_health PASSED",
            "tests/test_api.py::test_training_stream_validates_query_boundaries[epochs=4] SKIPPED",
            "=================== 6 passed, 1 skipped, 2 deselected in 1.42s ===================",
            "",
        ]
    )

    class FakePopen:
        def __init__(self, cmd, **kwargs):
            captured["cmd"] = list(cmd)
            captured["env"] = dict(kwargs.get("env") or {})
            self.stdout = io.StringIO(sample_stdout)
            self.returncode = 0
            self.terminated = False

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            return self.returncode

        def terminate(self):
            self.terminated = True
            self.returncode = -15

        def kill(self):
            self.terminated = True
            self.returncode = -9

    monkeypatch.setattr(testing_stream.subprocess, "Popen", FakePopen)

    resp = client.get("/api/v1/testing/stream")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert resp.headers["cache-control"] == "no-cache, no-transform"
    assert resp.headers["x-accel-buffering"] == "no"

    cmd = captured["cmd"]
    assert isinstance(cmd, list)
    assert "-k" in cmd and "not test_testing_stream_live" in cmd
    assert "-o" in cmd and "console_output_style=classic" in cmd

    env = captured["env"]
    assert isinstance(env, dict)
    assert env.get("PYTHONUNBUFFERED") == "1"
    assert env.get("REQUIRE_API_KEY") == "false"
    isolated_db_path = str(env.get("INDOCLICKBAIT_DB_PATH", ""))
    assert isolated_db_path.endswith(".db")
    assert "data\\indoclickbait.db" not in isolated_db_path.lower()
    assert "data/indoclickbait.db" not in isolated_db_path.lower()

    events = _parse_sse(resp.text)
    assert events[0][0] == "start"
    assert events[0][1] == {
        "suite_files": [
            "tests/test_preprocessing.py",
            "tests/test_predictor.py",
            "tests/test_api.py",
        ],
        "isolated_db": True,
    }

    cases = [payload for name, payload in events if name == "message"]
    assert len(cases) == 7
    assert [c["index"] for c in cases] == [1, 2, 3, 4, 5, 6, 7]
    assert [c["category"] for c in cases] == [
        "NLP Preprocessing",
        "ML Predictor",
        "REST API Contract",
        "Anti-SSRF Security",
        "Idempotency",
        "Commercial Auth & Rate Limiter",
        "SSE Streaming",
    ]
    assert cases[-1]["status"] == "SKIPPED"
    assert cases[-1]["progress_pct"] == 100.0

    done = events[-1][1]
    assert events[-1][0] == "done"
    assert done["total"] == 7
    assert done["passed"] == 6
    assert done["failed"] == 0
    assert done["skipped"] == 1
    assert done["pass_rate_pct"] == round((6 / 7) * 100.0, 2)
    assert done["exit_code"] == 0
    assert done["duration_sec"] >= 0.0
    assert not testing_stream.TESTING_LOCK.locked()


def test_testing_stream_live_returns_409_and_terminates_child_on_disconnect(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    import io

    import backend.testing_stream as testing_stream

    assert testing_stream.TESTING_LOCK.acquire(blocking=False)
    try:
        resp = client.get("/api/v1/testing/stream")
    finally:
        testing_stream.TESTING_LOCK.release()

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "TEST_RUN_ALREADY_RUNNING"

    state = {"terminated": False}

    class HangingPopen:
        def __init__(self, *_args, **_kwargs):
            self.stdout = io.StringIO(
                "collecting ... collected 2 items\n"
                "tests/test_predictor.py::test_predict_clickbait_headline PASSED\n"
            )
            self.returncode = None

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            self.returncode = 0 if self.returncode is None else self.returncode
            return self.returncode

        def terminate(self):
            state["terminated"] = True
            self.returncode = -15

        def kill(self):
            state["terminated"] = True
            self.returncode = -9

    monkeypatch.setattr(testing_stream.subprocess, "Popen", HangingPopen)
    handle = testing_stream.open_testing_stream()
    assert testing_stream.TESTING_LOCK.locked()
    assert next(handle.stream).startswith(":")
    assert "event: start" in next(handle.stream)
    testing_stream.close_testing_stream(handle)
    assert state["terminated"] is True
    assert not testing_stream.TESTING_LOCK.locked()


def test_cors_allow_origins_env_merges_with_default_origins(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv(
        "CORS_ALLOW_ORIGINS",
        " https://demo-uat.trycloudflare.com , https://uat.kampus.ac.id/ ",
    )

    for allowed_origin in (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://demo-uat.trycloudflare.com",
        "https://uat.kampus.ac.id",
    ):
        resp = client.options(
            "/api/v1/predict",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "POST",
            },
        )
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == allowed_origin

    blocked_resp = client.options(
        "/api/v1/predict",
        headers={
            "Origin": "https://asing-tidak-terdaftar.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert blocked_resp.status_code == 400
    assert blocked_resp.headers.get("access-control-allow-origin") is None


def test_spa_static_serving_fallback_traversal_and_api_404_preservation(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.main as backend_main

    secret_env = tmp_path / ".env"
    secret_env.write_text("SECRET_KEY=rahasia_jangan_bocor\n", encoding="utf-8")

    dist_dir = tmp_path / "frontend" / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html lang='id'><body><div id='root'>IndoClickbait Guard SPA</div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app-bundle.js").write_text(
        "console.log('indoclickbait-spa-ready');",
        encoding="utf-8",
    )
    (dist_dir / "favicon.svg").write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        encoding="utf-8",
    )

    monkeypatch.setattr(backend_main, "FRONTEND_DIST_DIR", dist_dir)

    # 1. GET / mengembalikan 200 HTML index.html
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers.get("content-type", "")
    assert "IndoClickbait Guard SPA" in root_resp.text

    # 2. File statis di bawah /assets maupun root dist dapat diakses
    js_resp = client.get("/assets/app-bundle.js")
    assert js_resp.status_code == 200
    assert "indoclickbait-spa-ready" in js_resp.text

    svg_resp = client.get("/favicon.svg")
    assert svg_resp.status_code == 200
    assert "<svg" in svg_resp.text

    # 3. Route navigasi SPA sisi klien mengembalikan fallback index.html
    spa_route_resp = client.get("/meja-redaksi/riwayat")
    assert spa_route_resp.status_code == 200
    assert "text/html" in spa_route_resp.headers.get("content-type", "")
    assert "IndoClickbait Guard SPA" in spa_route_resp.text

    # 4. Path traversal (../../.env, URL-encoded, backslash) & aset hilang wajib ditolak
    for malicious_path in (
        "/../../.env",
        "/..%2f..%2f.env",
        "/assets/..%2f..%2f.env",
        "/..%5c..%5c.env",
        "/.env",
        "/assets/tidak-ada.js",
    ):
        denied_resp = client.get(malicious_path)
        assert denied_resp.status_code == 404, f"Seharusnya ditolak: {malicious_path}"
        assert "rahasia_jangan_bocor" not in denied_resp.text
        assert denied_resp.json()["error"]["code"] == "NOT_FOUND"

    # 5. Endpoint API tidak dikenal (GET maupun POST) TETAP 404 JSON NOT_FOUND
    for method in ("GET", "POST"):
        api_404 = client.request(method, "/api/v1/tidak-ada")
        assert api_404.status_code == 404
        assert api_404.json()["error"]["code"] == "NOT_FOUND"

    bare_api_404 = client.get("/api/tidak-ada")
    assert bare_api_404.status_code == 404
    assert bare_api_404.json()["error"]["code"] == "NOT_FOUND"

    # 6. Swagger UI (/docs) dan /openapi.json tetap berfungsi normal
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200
    assert "Swagger UI" in docs_resp.text or "openapi.json" in docs_resp.text
    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert "/api/v1/health" in openapi_resp.json().get("paths", {})


def test_auth_spa_routes_accessible_without_api_key_when_enabled(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import backend.main as backend_main

    dist_dir = tmp_path / "dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>Editorial Desk</body></html>", encoding="utf-8")
    (dist_dir / "assets" / "style.css").write_text("body { color: #111; }", encoding="utf-8")

    monkeypatch.setattr(backend_main, "FRONTEND_DIST_DIR", dist_dir)
    monkeypatch.setenv("REQUIRE_API_KEY", "true")

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "Editorial Desk" in root_resp.text

    css_resp = client.get("/assets/style.css")
    assert css_resp.status_code == 200
    assert "color: #111" in css_resp.text

    # Sedangkan endpoint /api/v1/* selain /health tetap wajib X-API-Key
    protected_resp = client.get("/api/v1/history")
    assert protected_resp.status_code == 401
    assert protected_resp.json()["error"]["code"] == "UNAUTHORIZED_API_KEY"


def test_testing_stream_returns_403_when_live_testing_disabled(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    import backend.testing_stream as testing_stream

    spawned = {"called": False}

    def fail_if_spawned(*_args, **_kwargs):
        spawned["called"] = True
        raise RuntimeError("Subproses pytest tidak boleh dijalankan saat ALLOW_LIVE_TESTING_STREAM=false")

    monkeypatch.setenv("ALLOW_LIVE_TESTING_STREAM", "false")
    monkeypatch.setattr(testing_stream.subprocess, "Popen", fail_if_spawned)

    resp = client.get("/api/v1/testing/stream")
    assert resp.status_code == 403
    assert spawned["called"] is False
    body = resp.json()
    assert set(body.keys()) == {"error"}
    assert body["error"]["code"] == "FEATURE_DISABLED"
    assert isinstance(body["error"]["message"], str) and len(body["error"]["message"]) > 0
    assert not testing_stream.TESTING_LOCK.locked()
