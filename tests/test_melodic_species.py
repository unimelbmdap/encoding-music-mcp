"""Tests for the melodic species and species + cadences charts."""

import pandas as pd
import pytest

from src.encoding_music_mcp.tools.helpers import get_mei_filepath
from src.encoding_music_mcp.tools.intervals import _load_crim_score
from src.encoding_music_mcp.tools.visualisation.melodic_species import (
    plot_melodic_species,
)
from src.encoding_music_mcp.tools.visualisation.species_cadences import (
    plot_species_cadences,
)

FLORA = "Morley_1595_12_Flora_wilt_thou.mei"
GO_YE = "Morley_1595_01_Go_ye_my_canzonettes.mei"


def _points(payload, suffix=""):
    return [
        point
        for panel in payload["panels"]
        if panel["id"].endswith(suffix)
        for point in panel["points"]
    ]


def _crim_species(files, limit_to_entries=False):
    return pd.concat(
        [
            _load_crim_score(get_mei_filepath(f)).melodic_species(
                limit_to_entries=limit_to_entries
            )
            for f in files
        ]
    )


@pytest.mark.parametrize("files", [[FLORA], [FLORA, GO_YE]])
def test_voice_detail_matches_crim_plot_species(files):
    import crim_intervals.visualizations as viz

    payload = plot_melodic_species(
        filenames=files, limit_to_entries=False
    ).structured_content
    figure = viz.plot_species(_crim_species(files))

    crim = sorted(
        (f"V{trace.name}", round(x, 6), y)
        for trace in figure.data
        for x, y in zip(trace.x, trace.y, strict=True)
    )
    ours = sorted((p["group"], round(p["x"], 6), p["y"]) for p in _points(payload))
    assert ours == crim
    colours = {g["label"]: g["color"] for g in payload["groups"]}
    for trace in figure.data:
        assert trace.marker.color == colours[f"V{trace.name}"]
    assert list(figure.layout.yaxis.categoryarray) == payload["categories"]


def test_sections_match_crim_plot_species():
    import crim_intervals.visualizations as viz

    payload = plot_melodic_species(
        filename=FLORA, limit_to_entries=False, show_voice_detail=False
    ).structured_content
    figure = viz.plot_species(_crim_species([FLORA]), show_voice_detail=False)

    crim = sorted(
        (x, y, int(size))
        for trace in figure.data
        for x, y, size in zip(trace.x, trace.y, trace.marker.size, strict=True)
    )
    ours = sorted((p["section"], p["y"], p["count"]) for p in _points(payload))
    assert ours == crim
    assert [t["label"] for t in payload["x_ticks"]] == [
        "0%–20%",
        "20%–40%",
        "40%–60%",
        "60%–80%",
        "80%–100%",
    ]
    assert max(p["size"] for p in _points(payload)) == 1.0
    assert "5 sections" in payload["settings"]


def test_entries_only_notes_few_leaps():
    payload = plot_melodic_species(filename=FLORA).structured_content
    assert payload["settings"][0] == "entries only"
    assert any("limit_to_entries=False" in note for note in payload["notes"])


def test_custom_octave_order():
    payload = plot_melodic_species(
        filename=FLORA, limit_to_entries=False, octave_order=["DAD", "CGC"]
    ).structured_content
    assert payload["categories"][:2] == ["DAD", "CGC"]
    assert set(payload["categories"]) == {"DAD", "CGC", "GDG", "EBE"}


def test_species_cadences_matches_crim():
    import crim_intervals.visualizations as viz

    payload = plot_species_cadences(
        filename=FLORA, limit_to_entries=False
    ).structured_content
    piece = _load_crim_score(get_mei_filepath(FLORA))
    figure = viz.plot_species_cadences(
        piece.melodic_species(limit_to_entries=False), piece.cadences()
    )

    crim = sorted(
        (trace.name, round(x, 6), y)
        for trace in figure.data
        for x, y in zip(trace.x, trace.y, strict=True)
    )
    ours = sorted(
        (
            p["group"].removeprefix("V") if p["group"].startswith("V") else p["group"],
            round(p["x"], 6),
            p["y"],
        )
        for p in _points(payload)
    )
    assert ours == crim

    assert [p["label"] for p in payload["panels"]] == [
        "Melodic species by voice",
        "Cadences by type",
    ]
    assert [p["y_label"] for p in payload["panels"]] == ["Octave", "Tone"]
    sections = [g.get("section") for g in payload["groups"]]
    assert sections[:2] == ["Voice", "Voice"]
    assert set(sections[2:]) == {"Cadence Type"}
    assert all(g["shape"] == "diamond" for g in payload["groups"][2:])


def test_species_cadences_title_picks_one_piece():
    payload = plot_species_cadences(
        filenames=[FLORA, GO_YE], title="go ye", limit_to_entries=False
    ).structured_content
    assert payload["filenames"] == [GO_YE]
    several = plot_species_cadences(
        filenames=[FLORA, GO_YE], limit_to_entries=False
    ).structured_content
    assert len(several["panels"]) == 4
    assert several["panels"][0]["label"].endswith(": melodic species")
    with pytest.raises(ValueError, match="No piece matches"):
        plot_species_cadences(filenames=[FLORA, GO_YE], title="nowhere")


@pytest.mark.parametrize("tool", [plot_melodic_species, plot_species_cadences])
def test_missing_file(tool):
    with pytest.raises(FileNotFoundError):
        tool(filename="nonexistent_file.mei")
