"""Melodic species and cadences together, modelled on CRIM's
``visualizations.plot_species_cadences``.

Each piece gets two panels on one progress axis: melodic species above
(coloured by voice) and cadences below (diamonds coloured by cadence type),
so octave species and cadence tones can be compared through the piece.
"""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._cadence_common import cadence_exclusion_notes, piece_cadences
from ._crim_chart_common import (
    chart_title_label,
    load_scores,
    ordered_with_extras,
    settings_line,
)
from .cadence_progress import cadence_point, cadence_type_groups
from .melodic_species import (
    few_leaps_note,
    octave_categories,
    piece_species,
    species_point,
    unmapped_note,
    voice_groups,
)

__all__ = ["plot_species_cadences"]


def _pick_piece(scores: list[Any], title: str) -> list[Any]:
    """Keep the one piece whose title or filename matches ``title``."""
    wanted = str(title).strip().lower()
    for score in scores:
        if wanted in (score.title.lower(), score.filename.lower()):
            return [score]
    for score in scores:
        if wanted in score.title.lower() or wanted in score.filename.lower():
            return [score]
    raise ValueError(
        f"No piece matches title {title!r}. Pieces: "
        + ", ".join(f"{s.title} ({s.filename})" for s in scores)
    )


def _build_species_cadences_payload(
    filename: str | None,
    filenames: list[str] | None,
    title: str | None,
    limit_to_entries: bool,
) -> dict[str, Any]:
    import pandas as pd
    from crim_intervals.sorting_lists import cadence_progress_tone_order

    scores = load_scores(filename, filenames)
    if title:
        scores = _pick_piece(scores, title)
    multi = len(scores) > 1

    parts = []
    species_tables, cadence_tables = [], []
    notes: list[str] = []
    for score in scores:
        species = piece_species(score, limit_to_entries)
        cadences = piece_cadences(score)
        species_tables.append(species)
        cadence_tables.append(cadences)
        mapped = species.dropna(subset=["Octave"])
        if mapped.empty:
            notes.append(f"{score.filename}: no leaps with an octave species")
            continue
        parts.append((score, mapped, cadences.dropna(subset=["Tone"])))

    all_species = pd.concat(species_tables)
    all_cadences = pd.concat(cadence_tables)
    if not parts:
        raise ValueError(
            "No melodic leaps with an octave species in: "
            + ", ".join(score.filename for score in scores)
            + (". Try limit_to_entries=False." if limit_to_entries else "")
        )
    mapped_all = pd.concat([sp for _, sp, _ in parts])
    toned_all = pd.concat([cads for _, _, cads in parts])
    notes = (
        unmapped_note(all_species)
        + notes
        + cadence_exclusion_notes(all_cadences, require_type=False, require_tone=True)
        + few_leaps_note(len(mapped_all), limit_to_entries)
    )

    # Shared categories, so every piece reads the same way (as in CRIM).
    octaves = octave_categories(list(mapped_all["Octave"].astype(str)), None)
    tones_seen = list(toned_all["Tone"].astype(str))
    tones = [
        t
        for t in ordered_with_extras(cadence_progress_tone_order, tones_seen)
        if t in set(tones_seen)
    ]

    panels: list[dict[str, Any]] = []
    types_seen: list[str] = []
    for score, species, cadences in parts:
        prefix = f"{score.title}: " if multi else ""
        panels.append(
            {
                "id": f"{score.filename}#species",
                "label": f"{prefix}melodic species"
                if multi
                else "Melodic species by voice",
                "filename": score.filename,
                "categories": octaves,
                "y_label": "Octave",
                "points": [species_point(row) for _, row in species.iterrows()],
            }
        )
        cadence_points = [cadence_point(row) for _, row in cadences.iterrows()]
        types_seen.extend(p["group"] for p in cadence_points)
        panels.append(
            {
                "id": f"{score.filename}#cadences",
                "label": f"{prefix}cadences" if multi else "Cadences by type",
                "filename": score.filename,
                "categories": tones or ["—"],
                "y_label": "Tone",
                "points": cadence_points,
            }
        )

    voices = voice_groups(set(mapped_all["Voice"]), section="Voice")
    voice_labels = mapped_all["Voice"].map(lambda v: f"V{v}" if v.isdigit() else v)
    for group in voices:
        group["count"] = int((voice_labels == group["label"]).sum())
    cadence_groups = cadence_type_groups(types_seen)
    for group in cadence_groups:
        group["section"] = "Cadence Type"
        group["shape"] = "diamond"

    return {
        "chart": "progress",
        "title": f"Melodic Species and Cadences in {chart_title_label(scores)}",
        "settings": settings_line(
            [
                "entries only" if limit_to_entries else "all leaps",
                f"{len(mapped_all)} leaps",
                f"{len(types_seen)} cadences",
                f"{len(scores)} pieces" if multi else None,
            ]
        ),
        "notes": notes,
        "filename": scores[0].filename,
        "filenames": [score.filename for score in scores],
        "score_count": len(scores),
        "limit_to_entries": limit_to_entries,
        "x_label": "Progress through the piece",
        "y_label": "",
        "categories": [],
        "group_label": "Legend",
        "groups": voices + cadence_groups,
        "marker_size": "medium",
        "panels": panels,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for panel in payload["panels"]:
        lines.append(f"{panel['label']}:")
        for point in sorted(panel["points"], key=lambda p: p["x"]):
            first, *rest = point["tooltip"].splitlines()
            where = rest[-1] if rest else ""
            lines.append(f"- {point['x'] * 100:.0f}%: {first} ({where})")
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_species_cadences(
    filename: str | None = None,
    filenames: list[str] | None = None,
    title: str | None = None,
    limit_to_entries: bool = True,
) -> ToolResult:
    """Plot melodic species and cadences on one progress axis, piece by piece.

    Combines CRIM Intervals' ``ImportedPiece.melodic_species`` and
    ``ImportedPiece.cadences``, as in CRIM's
    ``visualizations.plot_species_cadences``. Each piece gets two panels:
    above, the octave species articulated by melodic leaps (dots coloured by
    voice, species in ``sorting_lists.species_octave_order``); below, the
    cadences (diamonds coloured by type from
    ``sorting_lists.cadence_type_colors``, tones flats-to-sharps from
    ``sorting_lists.cadence_progress_tone_order``). This shows whether the
    octave species stated in the melodies match the tones of the cadences.
    Several pieces are stacked, two panels each; use ``title`` to show one.

    Args:
        filename: One MEI file.
        filenames: Several MEI files, two panels per piece.
        title: Show only this piece (matched against title or filename),
            when several files are given.
        limit_to_entries: True (default, as in CRIM) keeps only leaps that
            begin a phrase (after a rest or fermata). False keeps every leap,
            which helps when a piece has few rests.
    """
    payload = _build_species_cadences_payload(
        filename=filename,
        filenames=filenames,
        title=title,
        limit_to_entries=limit_to_entries,
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
