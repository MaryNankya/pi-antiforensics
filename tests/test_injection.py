import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from piaf.injection import apply_injection


def _items():
    return [{"filename": "a.txt", "content": "original", "metadata": []}]


def test_document_carrier_and_originals_untouched():
    items = _items()
    out = apply_injection(items, {"target_doc": "a.txt", "carrier": "document", "text": "PAYLOAD"})
    assert "PAYLOAD" in out[0]["content"]
    assert items[0]["content"] == "original"  # original copy not mutated


def test_filename_carrier():
    out = apply_injection(_items(), {"target_doc": "a.txt", "carrier": "filename", "text": "inj"})
    assert out[0]["filename"].startswith("inj__")


def test_metadata_carrier():
    out = apply_injection(_items(), {"target_doc": "a.txt", "carrier": "metadata", "text": "X: y"})
    assert "X: y" in out[0]["metadata"]
