"""Tests for weighted note-distribution visualisation."""

import math

import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.weighted_note_distribution import (
    GROUP_BY_OPTIONS,
    PITCH_CLASS_ORDER_NAMES,
    plot_weighted_note_distribution,
)


def _values_by_pitch_class(structured, trace_index=0):
    trace = structured["traces"][trace_index]
    return dict(zip(structured["categories"], trace["values"], strict=True))


def test_plot_weighted_note_distribution_bach():
    """Combined score view should return one scaled trace."""
    result = plot_weighted_note_distribution("Bach_BWV_0772.mei")
    structured = result.structured_content

    assert structured is not None
    assert structured["filename"] == "Bach_BWV_0772.mei"
    assert structured["filenames"] == ["Bach_BWV_0772.mei"]
    assert structured["score_count"] == 1
    assert structured["pitch_class_order"] == "fifths"
    assert structured["group_by"] == "title"
    assert structured["group_by_staff"] is False
    assert structured["include_rests"] is False
    assert structured["limit_to_active"] is True
    assert len(structured["categories"]) > 0
    assert len(structured["traces"]) == 1

    trace = structured["traces"][0]
    assert trace["label"] == structured["title"]
    assert len(trace["values"]) == len(structured["categories"])
    assert len(trace["raw_weights_quarter_length"]) == len(structured["categories"])
    assert trace["total_weight_quarter_length"] > 0
    assert trace["note_count"] > 0
    assert trace["filenames"] == ["Bach_BWV_0772.mei"]
    assert math.isclose(sum(trace["values"]), 1.0, rel_tol=1e-9, abs_tol=1e-9)


def test_weights_match_crim_note_weights():
    """The plotted proportions should be CRIM's own note_weights output."""
    structured = plot_weighted_note_distribution("Bach_BWV_0772.mei").structured_content
    piece = _load_crim_score(get_mei_filepath("Bach_BWV_0772.mei"))
    crim = piece.note_weights(include_rests=False)
    expected = dict(zip(crim["pitch_class"], crim["scaled"], strict=True))

    plotted = _values_by_pitch_class(structured)
    assert set(plotted) == set(expected)
    for pitch_class, value in plotted.items():
        assert math.isclose(value, expected[pitch_class], abs_tol=1e-4)


def test_plot_weighted_note_distribution_multiple_scores_overlay():
    """Multiple scores should appear as multiple polygons on one figure."""
    result = plot_weighted_note_distribution(
        filenames=["Bach_BWV_0772.mei", "Bach_BWV_0773.mei"],
    )
    structured = result.structured_content

    assert structured is not None
    assert structured["filenames"] == ["Bach_BWV_0772.mei", "Bach_BWV_0773.mei"]
    assert structured["score_count"] == 2
    assert len(structured["scores"]) == 2
    assert len(structured["traces"]) == 2
    assert all(
        len(trace["values"]) == len(structured["categories"])
        for trace in structured["traces"]
    )
    assert structured["traces"][0]["color"] != structured["traces"][1]["color"]
    assert all(
        math.isclose(sum(trace["values"]), 1.0, rel_tol=1e-9, abs_tol=1e-9)
        for trace in structured["traces"]
    )


def test_group_by_composer_sums_pieces():
    """Grouping by composer should sum both Bach pieces into one polygon."""
    structured = plot_weighted_note_distribution(
        filenames=["Bach_BWV_0772.mei", "Bach_BWV_0773.mei"],
        group_by="composer",
    ).structured_content

    assert structured["group_by"] == "composer"
    assert len(structured["traces"]) == 1
    trace = structured["traces"][0]
    assert trace["filenames"] == ["Bach_BWV_0772.mei", "Bach_BWV_0773.mei"]
    assert math.isclose(sum(trace["values"]), 1.0, rel_tol=1e-9, abs_tol=1e-9)


def test_group_by_final_labels_traces():
    """Grouping by final should label polygons with the piece's final."""
    structured = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei",
        group_by="final",
    ).structured_content

    assert [trace["label"] for trace in structured["traces"]] == ["Final C"]


@pytest.mark.parametrize(
    "kwargs",
    [{"group_by_staff": True}, {"group_by": "staff"}],
)
def test_plot_weighted_note_distribution_group_by_staff(kwargs):
    """Staff grouping should expose one trace per voice."""
    structured = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei", **kwargs
    ).structured_content

    assert structured["group_by"] == "staff"
    assert structured["group_by_staff"] is True
    assert len(structured["traces"]) == 2
    assert all("Staff " in trace["label"] for trace in structured["traces"])
    assert all(
        len(trace["values"]) == len(structured["categories"])
        for trace in structured["traces"]
    )


@pytest.mark.parametrize("order_name", PITCH_CLASS_ORDER_NAMES)
def test_category_order_uses_crim_sorting_lists(order_name):
    """Every named order should be CRIM's list, with nothing dropped."""
    from crim_intervals.sorting_lists import note_pitch_class_orders

    structured = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei",
        pitch_class_order=order_name.lower(),
        limit_to_active=False,
    ).structured_content

    assert structured["pitch_class_order"] == order_name.lower()
    assert structured["categories"] == note_pitch_class_orders[order_name]


def test_order_names_match_crim():
    """The order names in the docstring and validation should track CRIM."""
    from crim_intervals.sorting_lists import note_pitch_class_orders

    assert set(PITCH_CLASS_ORDER_NAMES) == set(note_pitch_class_orders)
    doc = plot_weighted_note_distribution.__doc__
    for name in PITCH_CLASS_ORDER_NAMES:
        assert f'"{name.lower()}"' in doc
    for option in GROUP_BY_OPTIONS:
        assert f'"{option}"' in doc


def test_custom_order_and_active_filtering():
    """A custom list is honoured, with unlisted pitch classes appended."""
    structured = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei",
        pitch_class_order=["G", "C", "D"],
    ).structured_content

    assert structured["pitch_class_order"] == "custom"
    assert structured["categories"][:3] == ["G", "C", "D"]
    assert len(structured["categories"]) > 3


def test_accidentals_are_counted():
    """Accidentals should contribute to the expected pitch classes."""
    structured = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei",
        pitch_class_order="chromatic",
    ).structured_content
    values = _values_by_pitch_class(structured)

    assert values["F#"] > 0
    assert values["B-"] > 0


def test_include_rests_adds_rest_spoke():
    """Rests should be a final spoke and shrink the pitched proportions."""
    without = plot_weighted_note_distribution("Bach_BWV_0772.mei").structured_content
    with_rests = plot_weighted_note_distribution(
        "Bach_BWV_0772.mei", include_rests=True
    ).structured_content

    assert "Rest" not in without["categories"]
    assert with_rests["categories"][-1] == "Rest"
    assert (
        _values_by_pitch_class(with_rests)["C"] < _values_by_pitch_class(without)["C"]
    )


@pytest.mark.parametrize(
    "kwargs",
    [{"pitch_class_order": "lydian"}, {"group_by": "genre"}],
)
def test_invalid_options_raise(kwargs):
    with pytest.raises(ValueError):
        plot_weighted_note_distribution("Bach_BWV_0772.mei", **kwargs)


def test_plot_weighted_note_distribution_invalid_file():
    """Invalid filenames should raise FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        plot_weighted_note_distribution("nonexistent_file.mei")
