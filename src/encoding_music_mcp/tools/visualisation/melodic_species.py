"""Melodic species chart, modelled on CRIM's ``visualizations.plot_species``.

``ImportedPiece.melodic_species`` finds melodic leaps of a fourth, fifth or
octave and classifies each by the octave species it helps articulate (for
example C_5 and G_4 both articulate CGC). The chart places each leap on a
progress axis (0 = start, 1 = end) against the octave species.
"""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._crim_chart_common import (
    LoadedScore,
    chart_title_label,
    crim_colours,
    load_scores,
    ordered_with_extras,
    settings_line,
)
from .cadence_progress import _number

__all__ = ["plot_melodic_species"]

# A note suggests limit_to_entries=False when entries give fewer leaps.
_FEW_LEAPS = 5


def voice_sort_key(voice: str) -> tuple[Any, ...]:
    return (0, int(voice), voice) if voice.isdigit() else (1, 0, voice)


def piece_species(score: LoadedScore, limit_to_entries: bool) -> Any:
    """CRIM's melodic species table for one piece, voices as strings."""
    try:
        species = score.piece.melodic_species(limit_to_entries=limit_to_entries)
    except (ValueError, KeyError) as error:
        raise ValueError(
            f"Melodic species could not be found for {score.filename}. "
            f"CRIM reported: {error}"
        ) from error
    species = species.copy()
    species["Voice"] = species["Voice"].astype(str)
    return species


def unmapped_note(species: Any) -> list[str]:
    """CRIM drops (and reports) leaps with no octave species; so do we."""
    unmapped = species["Octave"].isna()
    if not unmapped.any():
        return []
    counts = species.loc[unmapped, "Interval"].value_counts()
    listed = ", ".join(f"{label} ({n})" for label, n in counts.items())
    n = int(unmapped.sum())
    return [
        f"{n} leap{'s have' if n != 1 else ' has'} no octave species and "
        f"{'are' if n != 1 else 'is'} not shown: {listed}"
    ]


def octave_categories(octaves: list[str], octave_order: list[str] | None) -> list[str]:
    """Octave species present, bottom to top, in CRIM's order plus extras."""
    from crim_intervals.sorting_lists import species_octave_order

    order = octave_order if octave_order else species_octave_order
    present = set(octaves)
    return [o for o in ordered_with_extras(order, octaves) if o in present]


def voice_groups(voices: set[str], section: str | None = None) -> list[dict[str, Any]]:
    """One legend entry per voice, in number order, in CRIM's colours."""
    colours = crim_colours()
    groups = []
    for i, voice in enumerate(sorted(voices, key=voice_sort_key)):
        group = {
            "label": f"V{voice}" if voice.isdigit() else voice,
            "color": colours[i % len(colours)],
        }
        if section:
            group["section"] = section
        groups.append(group)
    return groups


def species_point(row: Any, title: str | None = None) -> dict[str, Any]:
    """One leap as a progress-viewer dot: x Progress, y Octave, coloured by voice."""
    voice = str(row["Voice"])
    label = f"V{voice}" if voice.isdigit() else voice
    measure, beat = _number(row.get("Measure")), _number(row.get("Beat"))
    tooltip = [
        f"{label}: {row['Interval']} ({row['Species']}) → {row['Octave']}",
        f"m. {measure}, beat {beat}",
    ]
    if title:
        tooltip.insert(0, title)
    return {
        "x": float(row["Progress"]),
        "y": str(row["Octave"]),
        "group": label,
        "interval": str(row["Interval"]),
        "species": str(row["Species"]),
        "measure": None if measure == "?" else float(row["Measure"]),
        "beat": None if beat == "?" else float(row["Beat"]),
        "tooltip": "\n".join(tooltip),
    }


def few_leaps_note(count: int, limit_to_entries: bool) -> list[str]:
    if limit_to_entries and count < _FEW_LEAPS:
        return [
            f"Only {count} leap{'s' if count != 1 else ''} begin a phrase (after a "
            "rest). Use limit_to_entries=False to include every leap."
        ]
    return []


def _binned_points(
    species: Any, bins: int, title: str | None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """CRIM's show_voice_detail=False: counts per section and octave species."""
    import numpy as np
    import pandas as pd

    edges = np.linspace(0, 1, bins + 1)
    sections = [f"{lo:.0%}–{hi:.0%}" for lo, hi in zip(edges[:-1], edges[1:])]
    centres = [(lo + hi) / 2 for lo, hi in zip(edges[:-1], edges[1:])]
    df = species.copy()
    df["Section"] = pd.cut(
        df["Progress"].clip(0, 1), bins=edges, labels=sections, include_lowest=True
    )
    points = []
    for (section, octave), rows in df.groupby(["Section", "Octave"], observed=True):
        index = sections.index(str(section))
        measures = ", ".join(_number(m) for m in sorted(rows["Measure"].unique()))
        intervals = ", ".join(sorted(rows["Interval"].unique()))
        count = len(rows)
        tooltip = [
            f"{octave} in {section}: {count} leap{'s' if count != 1 else ''}",
            f"Intervals: {intervals}",
            f"Measures: {measures}",
        ]
        if title:
            tooltip.insert(0, title)
        points.append(
            {
                "x": centres[index],
                "y": str(octave),
                "group": "Leaps",
                "count": count,
                "section": sections[index],
                "tooltip": "\n".join(tooltip),
            }
        )
    ticks = [{"x": c, "label": s} for c, s in zip(centres, sections)]
    return points, ticks


def _build_species_payload(
    filename: str | None,
    filenames: list[str] | None,
    limit_to_entries: bool,
    show_voice_detail: bool,
    progress_bins: int,
    octave_order: list[str] | None,
) -> dict[str, Any]:
    import pandas as pd

    if int(progress_bins) < 1:
        raise ValueError("progress_bins must be at least 1")
    progress_bins = int(progress_bins)
    scores = load_scores(filename, filenames)
    multi = len(scores) > 1

    tables = []
    panels: list[dict[str, Any]] = []
    notes: list[str] = []
    ticks = None
    for score in scores:
        species = piece_species(score, limit_to_entries)
        tables.append(species)
        mapped = species.dropna(subset=["Octave"])
        if mapped.empty:
            notes.append(f"{score.filename}: no leaps with an octave species")
            continue
        title = score.title if multi else None
        if show_voice_detail:
            points = [species_point(row, title) for _, row in mapped.iterrows()]
        else:
            points, ticks = _binned_points(mapped, progress_bins, title)
        panels.append(
            {
                "id": score.filename,
                "label": score.title if multi else None,
                "filename": score.filename,
                "points": points,
            }
        )

    all_species = pd.concat(tables)
    mapped_all = all_species.dropna(subset=["Octave"])
    notes = unmapped_note(all_species) + notes
    if not panels:
        raise ValueError(
            "No melodic leaps with an octave species in: "
            + ", ".join(score.filename for score in scores)
            + (". Try limit_to_entries=False." if limit_to_entries else "")
        )
    notes += few_leaps_note(len(mapped_all), limit_to_entries)

    categories = octave_categories(list(mapped_all["Octave"].astype(str)), octave_order)
    if show_voice_detail:
        groups = voice_groups(set(mapped_all["Voice"]))
        counts = mapped_all["Voice"].map(lambda v: f"V{v}" if v.isdigit() else v)
        for group in groups:
            group["count"] = int((counts == group["label"]).sum())
        group_label = "Voice"
    else:
        # Dot size shows the number of leaps, scaled to the largest dot.
        largest = max(p["count"] for panel in panels for p in panel["points"])
        for panel in panels:
            for point in panel["points"]:
                point["size"] = point["count"] / largest
        groups = [
            {"label": "Leaps", "color": crim_colours()[0], "count": len(mapped_all)}
        ]
        group_label = "Leaps (dot size = number of leaps)"

    return {
        "chart": "progress",
        "title": f"Melodic Species in {chart_title_label(scores)}",
        "settings": settings_line(
            [
                "entries only" if limit_to_entries else "all leaps",
                "by voice" if show_voice_detail else f"{progress_bins} sections",
                f"{len(mapped_all)} leaps",
                "custom octave order" if octave_order else None,
                f"{len(scores)} pieces" if multi else None,
            ]
        ),
        "notes": notes,
        "filename": scores[0].filename,
        "filenames": [score.filename for score in scores],
        "score_count": len(scores),
        "limit_to_entries": limit_to_entries,
        "show_voice_detail": show_voice_detail,
        "progress_bins": progress_bins,
        "x_label": "Progress through the piece"
        if show_voice_detail
        else "Section of piece",
        "x_ticks": ticks,
        "y_label": "Octave",
        "categories": categories,
        "group_label": group_label,
        "groups": groups,
        "marker_size": "medium" if multi or not show_voice_detail else "large",
        "panels": panels,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for panel in payload["panels"]:
        if panel["label"]:
            lines.append(f"{panel['label']}:")
        totals: dict[str, int] = {}
        for point in panel["points"]:
            totals[point["y"]] = totals.get(point["y"], 0) + point.get("count", 1)
        lines.append(
            "- octave species: "
            + ", ".join(
                f"{octave} {totals[octave]}"
                for octave in reversed(payload["categories"])
                if octave in totals
            )
        )
        if payload["show_voice_detail"]:
            for point in sorted(panel["points"], key=lambda p: p["x"]):
                first = point["tooltip"].splitlines()
                lines.append(f"  {point['x'] * 100:.0f}%: {first[-2]} ({first[-1]})")
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_melodic_species(
    filename: str | None = None,
    filenames: list[str] | None = None,
    limit_to_entries: bool = True,
    show_voice_detail: bool = True,
    progress_bins: int = 5,
    octave_order: list[str] | None = None,
) -> ToolResult:
    """Plot the octave species articulated by melodic leaps across MEI scores.

    Uses CRIM Intervals' ``ImportedPiece.melodic_species``, which finds
    melodic leaps of a fourth, fifth or octave and classifies each by the
    octave species it helps articulate (e.g. C_5 and G_4 both articulate
    CGC; flats are written b, as in BbFBb). As in CRIM's
    ``visualizations.plot_species``, the x axis is progress through the
    piece and the y axis is the octave species, from
    ``crim_intervals.sorting_lists.species_octave_order`` (EbBbEb, BbFBb,
    FCF, CGC, GDG, DAD, AEA, EBE, BF#B, bottom to top). Several pieces get
    one row each. Leaps with no octave species are left out, with a note.

    Args:
        filename: One MEI file.
        filenames: Several MEI files, one row per piece.
        limit_to_entries: True (default, as in CRIM) keeps only leaps that
            begin a phrase: at the start, after a rest or after a fermata,
            where modal identity is stated most clearly. False keeps every
            leap. Pieces with few rests may have only a handful of entries.
        show_voice_detail: True (default) draws one dot per leap, coloured
            by voice. False cuts each piece into ``progress_bins`` equal
            sections, and each dot's size shows how many leaps articulate
            that octave species in that section.
        progress_bins: Number of sections when ``show_voice_detail`` is
            False (default 5, i.e. 0–20%, 20–40%, ...).
        octave_order: A custom bottom-to-top order of octave species, e.g.
            ``["FCF", "CGC", "GDG"]``. Species found but not listed are added
            at the top.
    """
    payload = _build_species_payload(
        filename=filename,
        filenames=filenames,
        limit_to_entries=limit_to_entries,
        show_voice_detail=show_voice_detail,
        progress_bins=progress_bins,
        octave_order=octave_order,
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
