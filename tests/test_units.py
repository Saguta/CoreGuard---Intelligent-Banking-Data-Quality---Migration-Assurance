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
