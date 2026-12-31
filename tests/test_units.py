import hashlib
import importlib.util

from conftest import ROOT

from coreguard.evaluate import evaluate
from coreguard.files import inspect_bytes
from coreguard.generate import _image_bytes, _pdf_bytes, generate


def _digest(folder):
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    return [(p.relative_to(folder).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()) for p in files]


def test_generator_is_reproducible(tmp_path):
    generate(tmp_path / "a", seed=1)
    generate(tmp_path / "b", seed=1)
    assert _digest(tmp_path / "a") == _digest(tmp_path / "b")


def test_inspect_good_and_damaged_files(config):
    for name, data in [("a.pdf", _pdf_bytes(["hello"])), ("a.png", _image_bytes(["hello"], "PNG")),
                       ("a.jpg", _image_bytes(["hello"], "JPEG"))]:
        _, format_ok, opens, sharpness = inspect_bytes(name, data)
        assert format_ok and opens
        assert sharpness is None or sharpness > config["blur_threshold"]
        assert inspect_bytes(name, data[: len(data) // 3])[2] is False
        assert inspect_bytes(name, b"plain text")[1] is False


def test_evaluate_reports_misses_and_false_alarms():
    result = evaluate({("A", "1"), ("B", "2")}, {("A", "1"), ("C", "3")})
    assert (result["precision"], result["recall"]) == (0.5, 0.5)
    assert result["missed"] == [("C", "3")] and result["unexpected"] == [("B", "2")]


def test_fabric_build_is_self_contained(tmp_path):
    spec = importlib.util.spec_from_file_location("build_fabric", ROOT / "scripts" / "build_fabric.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    text = module.build(tmp_path / "out.py").read_text(encoding="utf-8")
    compile(text, "coreguard_fabric.py", "exec")
    assert "from coreguard" not in text and "ground_truth" not in text


def test_report_escapes_values_from_the_data(tmp_path):
    from datetime import datetime

    from coreguard.report import write_report

    score = {"dimension": "OVERALL", "sign_off_status": "BLOCKED", "exceptions": 1,
             "critical_exceptions": 1, "customers_affected": 1, "legacy_customers": 1,
             "customer_pass_rate": 0.0, "batch_id": "T"}
    exception = {"severity": "CRITICAL", "rule_code": "NAME_MISMATCH", "entity_key": "L1",
                 "dimension": "accuracy",
                 "cif": "L1", "description": "d", "details": "<script>x</script>",
                 "detected_at": datetime(2026, 12, 31)}
    page = write_report([score], [exception], tmp_path, tmp_path).read_text(encoding="utf-8")
    assert "<script>x" not in page and "&lt;script&gt;x" in page


def test_server_only_serves_the_report_and_documents(tmp_path):
    import threading
    from http.client import HTTPConnection

    from coreguard.serve import make_server

    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.pdf").write_bytes(b"pdf")
    (tmp_path / "secret.txt").write_text("no")
    server = make_server(tmp_path, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def status(method, path, headers=None):
        connection = HTTPConnection("127.0.0.1", server.server_address[1])
        connection.request(method, path, headers=headers or {})
        code = connection.getresponse().status
        connection.close()
        return code

    try:
        assert status("GET", "/output/report.html") == 200
        assert status("GET", "/data/a.pdf") == 200
        assert status("GET", "/secret.txt") == 404
        assert status("GET", "/data/../secret.txt") == 404
        assert status("GET", "/data/a.pdf", {"Host": "evil.example"}) == 403
        assert status("POST", "/run") == 403
    finally:
        server.shutdown()
        server.server_close()
