"""Tests for the cadence type and tone bar chart."""

import math

import pandas as pd
import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.cadence_bar_chart import (
    BY_OPTIONS,
    CADENCE_TONE_ORDER_NAMES,
    plot_cadence_bar_chart,
)
from src.encoding_music_mcp.tools.visualisation._cadence_common import (
    GROUP_BY_OPTIONS,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"


def _payload(**kwargs):
    return plot_cadence_bar_chart(**kwargs).structured_content


def _crim_cadences(*filenames):
    return pd.concat(
        [_load_crim_score(get_mei_filepath(f)).cadences() for f in filenames]
    )


@pytest.mark.parametrize(
    ("by", "crim_by", "crim_order"),
    [("type", "CadType", None), ("tone", "Tone", "Fifths")],
)
def test_matches_crim_cadence_bar_chart(by, crim_by, crim_order):
    """Categories, percentages and colours should match CRIM's own chart."""
    import crim_intervals.visualizations as viz

    payload = _payload(filenames=[FLORA, GO_YE], by=by, tone_ordering="fifths")
    kwargs = {"tone_ordering": crim_order} if crim_order else {}
    figure = viz.cadence_bar_chart(_crim_cadences(FLORA, GO_YE), by=crim_by, **kwargs)

    assert len(figure.data) == len(payload["series"])
    for trace, series in zip(figure.data, payload["series"], strict=True):
        crim = dict(zip(trace.x, trace.y, strict=True))
        assert list(crim) == payload["categories"]
        for category, value in zip(payload["categories"], series["values"]):
            assert math.isclose(crim[category], value * 100, abs_tol=0.05)
        assert trace.marker.color == series["color"]


def test_counts_mode_matches_crim():
    import crim_intervals.visualizations as viz

    payload = _payload(filenames=[FLORA, GO_YE], percent=False)
    figure = viz.cadence_bar_chart(_crim_cadences(FLORA, GO_YE), percent=False)
    for trace, series in zip(figure.data, payload["series"], strict=True):
        assert list(trace.y) == series["counts"] == series["values"]
    assert payload["value_format"] == "count"
    assert "number of cadences" in payload["settings"]


def test_single_piece_by_type_uses_cadence_type_colours():
    from crim_intervals.sorting_lists import cadence_type_colors, cadence_type_order

    payload = _payload(filename=FLORA)

    assert payload["title"].startswith("Cadence Types in Morley, Thomas: Flora")
    assert payload["color_by"] == "category"
    assert payload["categories"] == [
        t for t in cadence_type_order if t in payload["categories"]
    ]
    for category in payload["categories"]:
        assert payload["category_colors"][category] == cadence_type_colors[category]
    series = payload["series"][0]
    assert math.isclose(sum(series["values"]), 1.0)
    assert series["total"] == 10


def test_unclassified_cadence_is_reported():
    payload = _payload(filename=FLORA)
    assert payload["notes"] == [
        "1 cadence has no cadence type (CRIM could not classify it) and is not shown"
    ]


def test_several_pieces_colour_by_group():
    payload = _payload(filenames=[FLORA, GO_YE], by="tone")
    assert payload["color_by"] == "series"
    assert payload["category_colors"] == {}
    assert payload["title"] == "Cadence Tones by Title"
    assert "tone order: Diatonic" in payload["settings"]


def test_group_by_composer_combines_pieces():
    payload = _payload(filenames=[FLORA, GO_YE], group_by="composer")
    assert [s["label"] for s in payload["series"]] == ["Morley, Thomas"]
    assert payload["series"][0]["total"] == 18
    assert payload["title"] == "Cadence Types by Composer"


def test_group_by_final_labels():
    payload = _payload(filenames=[FLORA, GO_YE], group_by="final", by="tone")
    assert [s["label"] for s in payload["series"]] == ["Final G", "Final F"]


def test_custom_tone_order_appends_unlisted_tones():
    payload = _payload(filename=FLORA, by="tone", tone_ordering=["G"])
    assert payload["categories"] == ["G", "D"]
    assert "custom tone order" in payload["settings"]


def test_option_names_in_docstring():
    from crim_intervals.sorting_lists import cadence_tone_orders

    assert set(CADENCE_TONE_ORDER_NAMES) == set(cadence_tone_orders)
    doc = plot_cadence_bar_chart.__doc__
    for name in CADENCE_TONE_ORDER_NAMES:
        assert f'"{name.lower()}"' in doc
    for option in GROUP_BY_OPTIONS + BY_OPTIONS:
        assert f'"{option}"' in doc


@pytest.mark.parametrize(
    "kwargs",
    [{"by": "goal"}, {"group_by": "genre"}, {"tone_ordering": "lydian"}],
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        plot_cadence_bar_chart(filename=FLORA, **kwargs)


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_cadence_bar_chart(filename="nonexistent_file.mei")
