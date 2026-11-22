"""Tests for the note (pitch) bar chart."""

import math

import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.note_distribution import (
    PITCH_ORDER_OPTIONS,
    plot_note_distribution,
)
from src.encoding_music_mcp.tools.visualisation._bar_common import (
    GROUP_BY_OPTIONS,
    LAYOUT_OPTIONS,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"
BACH = "Bach_BWV_0772.mei"


def _payload(**kwargs):
    return plot_note_distribution(**kwargs).structured_content


@pytest.mark.parametrize("filename", [FLORA, BACH])
def test_matches_crim_tutorial_recipe(filename):
    """The 'Bar Graphs of Notes in Each Voice' recipe, step by step."""
    from crim_intervals.sorting_lists import sort_pitch_values

    piece = _load_crim_score(get_mei_filepath(filename))
    nr = piece.notes()
    voices = nr.columns.to_list()
    long = nr.melt(value_vars=voices, var_name="Voice", value_name="Pitch").dropna(
        subset=["Pitch"]
    )
    long = long[long["Pitch"] != "Rest"]
    counts = long.groupby(["Pitch", "Voice"]).size()
    pitch_list = sort_pitch_values(long["Pitch"].unique())

    payload = _payload(filename=filename)
    assert payload["categories"] == pitch_list
    assert [s["label"] for s in payload["series"]] == [
        f"V{i}" for i in range(1, len(voices) + 1)
    ]
    for voice, series in zip(voices, payload["series"], strict=True):
        expected = [int(counts.get((pitch, voice), 0)) for pitch in pitch_list]
        assert series["counts"] == expected


def test_duration_weights_match_crim_note_weights():
    from crim_intervals.sorting_lists import extract_letter

    piece = _load_crim_score(get_mei_filepath(FLORA))
    weights = piece.note_weights(include_rests=False)
    expected = dict(zip(weights["pitch_class"], weights["count"], strict=True))

    payload = _payload(filename=FLORA, weight_by_duration=True)
    by_class: dict[str, float] = {}
    for series in payload["series"]:
        for pitch, amount in zip(payload["categories"], series["counts"], strict=True):
            pc = extract_letter(pitch, include_rests=False)
            by_class[pc] = by_class.get(pc, 0.0) + amount
    for pc, amount in expected.items():
        assert math.isclose(by_class.get(pc, 0.0), amount)
    assert payload["count_label"] == "quarter notes"
    assert payload["y_label"] == "Duration (quarter notes)"


def test_recta_order_and_custom_order():
    from crim_intervals.sorting_lists import recta_order

    recta = _payload(filename=FLORA, pitch_order="recta")
    positions = [recta_order.index(p) for p in recta["categories"] if p in recta_order]
    assert positions == sorted(positions)
    assert "musica recta order" in recta["settings"]

    custom = _payload(filename=FLORA, pitch_order=["G4", "D5", "C2"])
    assert custom["categories"] == ["G4", "D5", "C2"]
    assert any(n.startswith("Not found in the music: C2") for n in custom["notes"])


def test_rests_and_unisons():
    with_rests = _payload(filename=FLORA, include_rests=True)
    assert "Rest" in with_rests["categories"]
    plain = sum(s["total"] for s in _payload(filename=FLORA)["series"])
    combined = sum(
        s["total"] for s in _payload(filename=FLORA, combine_unisons=True)["series"]
    )
    assert combined <= plain


def test_compare_pieces_as_percent():
    payload = _payload(
        filenames=[FLORA, GO_YE], group_by="title", layout="facet", percent=True
    )
    assert [s["filenames"] for s in payload["series"]] == [[FLORA], [GO_YE]]
    for series in payload["series"]:
        assert math.isclose(sum(series["values"]), 1.0)
    assert "percent of each group's notes" in payload["settings"]


def test_option_names_in_docstring():
    doc = plot_note_distribution.__doc__
    for option in PITCH_ORDER_OPTIONS + GROUP_BY_OPTIONS + LAYOUT_OPTIONS:
        assert f'"{option}"' in doc


@pytest.mark.parametrize(
    "kwargs", [{"pitch_order": "fifths"}, {"group_by": "staff"}, {"layout": "pie"}]
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        plot_note_distribution(filename=FLORA, **kwargs)


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_note_distribution(filename="nonexistent_file.mei")
