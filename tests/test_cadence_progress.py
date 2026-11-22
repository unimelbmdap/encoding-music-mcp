"""Tests for the cadence progress chart."""

import pandas as pd
import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.cadence_progress import (
    CADENCE_TONE_ORDER_NAMES,
    DEFAULT_TONE_ORDER,
    plot_cadence_progress,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"


def _payload(**kwargs):
    return plot_cadence_progress(**kwargs).structured_content


def _points(payload):
    return [point for panel in payload["panels"] for point in panel["points"]]


@pytest.mark.parametrize("files", [[FLORA], [FLORA, GO_YE]])
def test_matches_crim_cadence_progress(files):
    """Dots, tone order and type colours should match CRIM's own chart."""
    import crim_intervals.visualizations as viz

    payload = _payload(filenames=files)
    cadences = pd.concat(
        [_load_crim_score(get_mei_filepath(f)).cadences() for f in files]
    )
    figure = viz.cadence_progress(cadences)

    crim_dots = sorted(
        (trace.name, round(x, 6), y)
        for trace in figure.data
        for x, y in zip(trace.x, trace.y, strict=True)
    )
    ours = sorted((p["group"], round(p["x"], 6), p["y"]) for p in _points(payload))
    assert ours == crim_dots

    colours = {g["label"]: g["color"] for g in payload["groups"]}
    for trace in figure.data:
        assert trace.marker.color == colours[trace.name]
    assert list(figure.layout.yaxis.categoryarray) == payload["categories"]


def test_single_piece_payload():
    payload = _payload(filename=FLORA)

    assert payload["chart"] == "progress"
    assert payload["title"].startswith("Progress of Cadences in Morley, Thomas: Flora")
    assert payload["settings"] == ["10 cadences"]
    assert payload["categories"] == ["G", "D"]  # flats_to_sharps: G below D
    assert len(payload["panels"]) == 1 and payload["panels"][0]["label"] is None
    assert [g["label"] for g in payload["groups"]] == [
        "Authentic",
        "Clausula Vera",
        "Evaded Clausula Vera",
    ]
    first = min(_points(payload), key=lambda p: p["x"])
    assert first["measure"] == 21 and first["beat"] == 1
    assert first["tooltip"] == "Authentic on D\nm. 21, beat 1"


def test_several_pieces_get_one_panel_each():
    payload = _payload(filenames=[FLORA, GO_YE])
    assert [panel["filename"] for panel in payload["panels"]] == [FLORA, GO_YE]
    assert payload["panels"][1]["label"].startswith("Go ye my canzonettes")
    assert payload["categories"] == ["F", "C", "G", "D"]
    assert payload["title"] == "Progress of Cadences in Corpus"
    assert payload["marker_size"] == "medium"


def test_named_and_custom_tone_orders():
    from crim_intervals.sorting_lists import cadence_tone_orders

    assert set(CADENCE_TONE_ORDER_NAMES) == set(cadence_tone_orders)
    payload = _payload(filenames=[FLORA, GO_YE], tone_ordering="diatonic")
    assert payload["categories"] == ["C", "D", "F", "G"]
    assert "tone order: Diatonic" in payload["settings"]
    payload = _payload(filename=FLORA, tone_ordering=["D"])
    assert payload["categories"] == ["D", "G"]


def test_option_names_in_docstring():
    doc = plot_cadence_progress.__doc__
    for name in (DEFAULT_TONE_ORDER, *(n.lower() for n in CADENCE_TONE_ORDER_NAMES)):
        assert f'"{name}"' in doc


def test_untoned_cadence_is_reported():
    payload = _payload(filename=FLORA)
    assert payload["notes"] == [
        "1 cadence has no cadence type (CRIM could not classify it) and is not shown"
    ]


def test_invalid_tone_ordering():
    with pytest.raises(ValueError, match="flats_to_sharps"):
        plot_cadence_progress(filename=FLORA, tone_ordering="lydian")


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_cadence_progress(filename="nonexistent_file.mei")
