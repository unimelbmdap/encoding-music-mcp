"""Tests for the cadence tone radar chart."""

import math

import pandas as pd
import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation._cadence_common import (
    GROUP_BY_OPTIONS,
)
from src.encoding_music_mcp.tools.visualisation.cadence_radar import (
    CADENCE_TONE_ORDER_NAMES,
    plot_cadence_radar,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"


def _payload(**kwargs):
    return plot_cadence_radar(**kwargs).structured_content


def test_single_piece_payload():
    payload = _payload(filename=FLORA)

    assert payload["chart"] == "radar"
    assert payload["title"].startswith("Cadence Tones in Morley, Thomas: Flora")
    assert payload["tone_ordering"] == "diatonic"
    assert payload["group_by"] == "title"
    assert len(payload["series"]) == 1
    series = payload["series"][0]
    assert len(series["values"]) == len(payload["categories"])
    assert math.isclose(sum(series["values"]), 1.0)
    assert sum(series["counts"]) == series["total"]


def test_matches_crim_cadence_radar():
    """Tones, percentages and colours should match CRIM's own chart."""
    import crim_intervals.visualizations as viz

    payload = _payload(filenames=[FLORA, GO_YE], tone_ordering="fifths")
    cadences = pd.concat(
        [_load_crim_score(get_mei_filepath(f)).cadences() for f in (FLORA, GO_YE)]
    )
    figure = viz.cadence_radar(cadences, tone_ordering="Fifths")

    assert len(figure.data) == len(payload["series"])
    for trace, series in zip(figure.data, payload["series"], strict=True):
        # CRIM closes each polygon by repeating the first spoke
        assert list(trace.theta)[:-1] == payload["categories"]
        for crim_percent, value in zip(list(trace.r)[:-1], series["values"]):
            assert math.isclose(crim_percent, value * 100, abs_tol=0.05)
        assert trace.line.color == series["color"]


def test_order_names_match_crim():
    from crim_intervals.sorting_lists import cadence_tone_orders

    assert set(CADENCE_TONE_ORDER_NAMES) == set(cadence_tone_orders)
    doc = plot_cadence_radar.__doc__
    for name in CADENCE_TONE_ORDER_NAMES:
        assert f'"{name.lower()}"' in doc
    for option in GROUP_BY_OPTIONS:
        assert f'"{option}"' in doc


def test_all_tones_follow_crim_order():
    from crim_intervals.sorting_lists import cadence_tone_orders

    payload = _payload(filename=FLORA, tone_ordering="thirds", limit_to_active=False)
    assert (
        payload["categories"][: len(cadence_tone_orders["Thirds"])]
        == (cadence_tone_orders["Thirds"])
    )
    assert "all tones" in payload["settings"]


def test_custom_order_appends_unlisted_tones():
    payload = _payload(filename=FLORA, tone_ordering=["D"])
    assert payload["categories"] == ["D", "G"]
    assert payload["tone_ordering"] == "custom"


def test_group_by_composer_combines_pieces():
    payload = _payload(filenames=[FLORA, GO_YE], group_by="composer")
    assert [s["label"] for s in payload["series"]] == ["Morley, Thomas"]
    assert payload["series"][0]["filenames"] == [FLORA, GO_YE]
    assert payload["series_label"] == "Composers"


def test_group_by_final_labels():
    payload = _payload(filenames=[FLORA, GO_YE], group_by="final")
    assert [s["label"] for s in payload["series"]] == ["Final G", "Final F"]


def test_untoned_cadences_are_reported():
    # Flora's one untoned row has no cadence type either, so it is reported
    # as unclassified rather than as evaded or abandoned.
    payload = _payload(filename=FLORA)
    assert payload["notes"] == [
        "1 cadence has no cadence type (CRIM could not classify it) and is not shown"
    ]


@pytest.mark.parametrize(
    "kwargs",
    [{"tone_ordering": "lydian"}, {"group_by": "genre"}],
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        plot_cadence_radar(filename=FLORA, **kwargs)


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_cadence_radar(filename="nonexistent_file.mei")
