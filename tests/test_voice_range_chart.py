"""Tests for the weighted voice range chart."""

import pandas as pd
import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.voice_range_chart import (
    PIECE_ORDER_OPTIONS,
    plot_voice_range_chart,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"
MORLEY = [
    "Morley_1595_01_Go_ye_my_canzonettes.mei",
    "Morley_1595_02_When_lo_by_break.mei",
    "Morley_1595_03_Sweet_nymph.mei",
    "Morley_1595_04_I_go_before.mei",
    "Morley_1595_12_Flora_wilt_thou.mei",
]


def _payload(**kwargs):
    return plot_voice_range_chart(**kwargs).structured_content


def _rows(payload):
    return [(p["title"], r) for p in payload["pieces"] for r in p["rows"]]


@pytest.mark.parametrize("piece_order", ["mass", "range", "alpha", "given"])
def test_matches_crim_voice_range_chart(piece_order):
    """Row order, bars, voice colours and reference lines should match CRIM."""
    import crim_intervals.visualizations as viz

    payload = _payload(filenames=MORLEY, piece_order=piece_order)
    ranges = pd.concat(
        [_load_crim_score(get_mei_filepath(f)).voice_ranges() for f in MORLEY]
    )
    figure = viz.voice_range_chart(ranges, piece_order=piece_order)

    labels = [f"{title}  [V{row['voice']}]" for title, row in _rows(payload)]
    assert labels == list(figure.layout.yaxis.categoryarray)

    crim_bars = {}
    for trace in figure.data:
        for label, base, span in zip(trace.y, trace.base, trace.x, strict=True):
            crim_bars[label] = (base, base + span, trace.marker.color)
    for label, (_, row) in zip(labels, _rows(payload), strict=True):
        assert crim_bars[label] == (row["low_ps"], row["high_ps"], row["color"])

    crim_lines = sorted(shape.x0 for shape in figure.layout.shapes)
    assert sorted(line["ps"] for line in payload["reference_lines"]) == crim_lines


def test_single_piece_payload():
    payload = _payload(filename=FLORA)

    assert payload["chart"] == "range"
    assert payload["title"].startswith("Voice Ranges in Morley, Thomas: Flora")
    assert payload["settings"] == ["top 7 pitches by duration"]
    rows = payload["pieces"][0]["rows"]
    assert [(r["voice"], r["range"]) for r in rows] == [
        ("1", "G4 to E5"),
        ("2", "D4 to D5"),
    ]
    assert payload["reference_final"] == "G"
    assert [line["label"] for line in payload["reference_lines"]] == [
        "D3",
        "G3",
        "D4",
        "G4",
        "D5",
        "G5",
    ]
    assert all(
        "#" not in t["label"] and "-" not in t["label"] for t in payload["ticks"]
    )


def test_top_n_none_gives_full_range():
    weighted = _payload(filename=FLORA)["pieces"][0]["rows"]
    full = _payload(filename=FLORA, top_n=None)["pieces"][0]["rows"]
    assert [r["range"] for r in full] == ["D4 to G5", "D4 to G5"]
    for w, f in zip(weighted, full, strict=True):
        assert f["low_ps"] <= w["low_ps"] and f["high_ps"] >= w["high_ps"]
    assert "full range" in _payload(filename=FLORA, top_n=None)["settings"]


def test_top_n_matches_crim():
    piece = _load_crim_score(get_mei_filepath(FLORA))
    expected = list(piece.voice_ranges(top_n=3)["Range"])
    rows = _payload(filename=FLORA, top_n=3)["pieces"][0]["rows"]
    assert [r["range"] for r in rows] == expected


def test_final_filter_accepts_flat_spelling_and_draws_lines():
    payload = _payload(filenames=[FLORA, GO_YE], final="g")
    assert [p["filename"] for p in payload["pieces"]] == [FLORA]
    assert payload["reference_final"] == "G"
    assert "final: G" in payload["settings"]


def test_several_finals_have_no_reference_lines():
    payload = _payload(filenames=[FLORA, GO_YE])
    assert payload["reference_lines"] == []
    assert any("different finals" in note for note in payload["notes"])


def test_missing_final_lists_finals_found():
    with pytest.raises(ValueError, match="Finals found"):
        plot_voice_range_chart(filenames=[FLORA, GO_YE], final="A")


def test_custom_piece_order_by_filename_and_title():
    payload = _payload(filenames=[FLORA, GO_YE], piece_order=[FLORA])
    assert [p["filename"] for p in payload["pieces"]] == [FLORA, GO_YE]
    assert any("added at the end" in note for note in payload["notes"])
    assert payload["piece_order"] == "custom piece order"


def test_voice_filter():
    payload = _payload(filename=FLORA, voices=["2"])
    assert [r["voice"] for r in payload["pieces"][0]["rows"]] == ["2"]


def test_option_names_in_docstring():
    doc = plot_voice_range_chart.__doc__
    for option in PIECE_ORDER_OPTIONS:
        assert f'"{option}"' in doc


@pytest.mark.parametrize("kwargs", [{"piece_order": "date"}, {"top_n": 0}])
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        plot_voice_range_chart(filename=FLORA, **kwargs)


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_voice_range_chart(filename="nonexistent_file.mei")
