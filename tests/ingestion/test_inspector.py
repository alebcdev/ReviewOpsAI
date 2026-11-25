
import csv

import pytest

from backend.app.services.ingestion.inspector import _detect_delimiter


def force_sniffer_error(*args, **kwargs):
    raise csv.Error("forced test")


def test_detect_delimiter_raises_when_fallback_is_ambiguous(monkeypatch):
    monkeypatch.setattr(
        csv.Sniffer,
        "sniff",
        force_sniffer_error,
    )

    sample = "a,b;c|d\n1,2;3|4\n"

    with pytest.raises(
        ValueError,
        match="Ambiguous CSV delimiter",
    ):
        _detect_delimiter(sample)


def test_detect_delimiter_fallback_handles_multiline_quoted_fields(
    monkeypatch,
):
    monkeypatch.setattr(
        csv.Sniffer,
        "sniff",
        force_sniffer_error,
    )

    sample = (
        "review_text;product\n"
        '"Primera línea\n'
        'segunda línea";Producto A\n'
        "Otra reseña;Producto B\n"
    )

    result = _detect_delimiter(sample)

    assert result == ";"