"""Tests for the melodic and harmonic interval bar chart."""

import math

import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.interval_distribution import (
    GROUP_BY_OPTIONS,
    INTERVAL_TYPES,
    KIND_OPTIONS,
    LAYOUT_OPTIONS,
    plot_interval_distribution,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"
BACH = "Bach_BWV_0772.mei"


def _payload(**kwargs):
    return plot_interval_distribution(**kwargs).structured_content


def _tutorial_counts(filename, interval_type, kind="q", compound=True, directed=True):
    """The recipe from CRIM tutorials 06 and 07, step by step."""
    from crim_intervals.sorting_lists import sort_interval_values

    piece = _load_crim_score(get_mei_filepath(filename))
    method = piece.melodic if interval_type == "melodic" else piece.harmonic
    table = piece.numberParts(method(kind=kind, compound=compound, directed=directed))
    voices = table.columns.to_list()
    long = (
        table.rename_axis("Offset")
        .reset_index()
        .melt(
            id_vars="Offset", value_vars=voices, var_name="Voice", value_name="Interval"
        )
    )
    long = long.dropna(subset=["Interval"])
    long["Interval"] = long["Interval"].astype(str)
    long = long[long["Interval"] != "Rest"]
    order = sort_interval_values(long["Interval"], include_rests=True)
    counts = long.groupby(["Voice", "Interval"]).size()
    return voices, order, counts


@pytest.mark.parametrize(
    ("filename", "interval_type", "kind"),
    [
        (FLORA, "melodic", "q"),
        (FLORA, "melodic", "d"),
        (BACH, "melodic", "c"),
        (FLORA, "harmonic", "q"),
        (BACH, "harmonic", "z"),
    ],
)
def test_matches_crim_tutorial_recipe(filename, interval_type, kind):
    payload = _payload(filename=filename, interval_type=interval_type, kind=kind)
    voices, order, counts = _tutorial_counts(filename, interval_type, kind)

    assert payload["categories"] == order
    assert len(payload["series"]) == len(voices)
    for voice, series in zip(voices, payload["series"], strict=True):
        expected = [int(counts.get((voice, interval), 0)) for interval in order]
        assert series["counts"] == expected


def test_voice_labels_and_colours():
    from crim_intervals.visualizations import contrasting_colors

    melodic = _payload(filename=FLORA)
    assert [s["label"] for s in melodic["series"]] == ["V1", "V2"]
    assert [s["color"] for s in melodic["series"]] == list(contrasting_colors[:2])
    assert melodic["series_label"] == "Voices"
    harmonic = _payload(filename=FLORA, interval_type="harmonic")
    assert [s["label"] for s in harmonic["series"]] == ["V2–V1"]
    assert harmonic["series_label"] == "Voice pairs"


def test_settings_and_title():
    payload = _payload(filename=FLORA, kind="d", compound=False, directed=False)
    assert payload["title"].startswith(
        "Distribution of Melodic Intervals in Morley, Thomas: Flora"
    )
    assert payload["settings"][0] == "melodic: diatonic, undirected, simple"
    assert payload["x_label"] == "Interval (diatonic)"
    assert all(not c.startswith("-") for c in payload["categories"])


def test_rests_are_optional():
    assert "Rest" not in _payload(filename=FLORA)["categories"]
    with_rests = _payload(filename=FLORA, include_rests=True)
    assert with_rests["categories"][-1] == "Rest"
    assert "rests included" in with_rests["settings"]


def test_group_by_title_compares_pieces():
    payload = _payload(filenames=[FLORA, GO_YE], group_by="title", layout="grouped")
    assert [s["filenames"] for s in payload["series"]] == [[FLORA], [GO_YE]]
    assert payload["title"].endswith("in Corpus")


def test_group_by_none_combines_voices():
    payload = _payload(filename=FLORA, group_by="none")
    by_voice = _payload(filename=FLORA)
    assert len(payload["series"]) == 1
    combined = [
        sum(column) for column in zip(*(s["counts"] for s in by_voice["series"]))
    ]
    assert payload["series"][0]["counts"] == combined


def test_percent_stacked_shares_one_whole():
    payload = _payload(filename=FLORA, percent=True)
    total = sum(sum(s["values"]) for s in payload["series"])
    assert math.isclose(total, 1.0)
    assert "percent of all intervals" in payload["settings"]


def test_percent_grouped_is_within_each_group():
    payload = _payload(
        filenames=[FLORA, GO_YE], group_by="title", layout="facet", percent=True
    )
    for series in payload["series"]:
        assert math.isclose(sum(series["values"]), 1.0)
    assert payload["layout"] == "facet"


def test_custom_interval_order():
    payload = _payload(filename=FLORA, interval_order=["-M2", "-m2", "m2", "M2", "A4"])
    assert payload["categories"] == ["-M2", "-m2", "m2", "M2", "A4"]
    assert any(
        note.startswith("Not found in the music: A4") for note in payload["notes"]
    )
    assert any("not in interval_order" in note for note in payload["notes"])


def test_option_names_in_docstring():
    doc = plot_interval_distribution.__doc__
    for option in INTERVAL_TYPES + KIND_OPTIONS + GROUP_BY_OPTIONS + LAYOUT_OPTIONS:
        assert f'"{option}"' in doc


@pytest.mark.parametrize(
    "kwargs",
    [
        {"interval_type": "vertical"},
        {"kind": "x"},
        {"group_by": "staff"},
        {"layout": "pie"},
    ],
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        plot_interval_distribution(filename=FLORA, **kwargs)


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        plot_interval_distribution(filename="nonexistent_file.mei")
