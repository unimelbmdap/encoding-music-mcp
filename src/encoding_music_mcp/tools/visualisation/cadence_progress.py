"""Cadence progress chart, modelled on CRIM's ``visualizations.cadence_progress``."""

from __future__ import annotations

import math
from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._cadence_common import cadence_exclusion_notes, piece_cadences
from ._crim_chart_common import (
    chart_title_label,
    crim_colours,
    load_scores,
    ordered_with_extras,
    resolve_named_order,
    settings_line,
)

__all__ = ["plot_cadence_progress"]

# CRIM's default for this chart is sorting_lists.cadence_progress_tone_order
# (flats at the bottom, sharps at the top). The named cadence_tone_orders are
# also accepted. Kept literal so the docstring works without importing CRIM; a
# test checks they stay in sync.
DEFAULT_TONE_ORDER = "flats_to_sharps"
CADENCE_TONE_ORDER_NAMES = ("Diatonic", "Fifths", "Thirds", "Chromatic")

_UNCLASSIFIED = "Unclassified"
_UNCLASSIFIED_COLOUR = "#9AA1AC"


def _number(value: Any) -> str:
    """Measure or beat as CRIM prints it: 21 rather than 21.0, 2.5 kept."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "?"
    value = float(value)
    return str(int(value)) if value.is_integer() else f"{value:g}"


def cadence_point(row: Any, title: str | None = None) -> dict[str, Any]:
    """One cadence as a progress-viewer dot: x Progress, y Tone, coloured by type.

    ``title`` (for charts of several pieces) is added to the tooltip.
    """
    import pandas as pd

    tone = str(row["Tone"])
    cad_type = str(row["CadType"]) if pd.notna(row.get("CadType")) else _UNCLASSIFIED
    measure, beat = _number(row.get("Measure")), _number(row.get("Beat"))
    tooltip = [f"{cad_type} on {tone}", f"m. {measure}, beat {beat}"]
    if title:
        tooltip.insert(0, title)
    return {
        "x": float(row["Progress"]),
        "y": tone,
        "group": cad_type,
        "measure": None if measure == "?" else float(row["Measure"]),
        "beat": None if beat == "?" else float(row["Beat"]),
        "tooltip": "\n".join(tooltip),
    }


def cadence_type_groups(types_seen: list[str]) -> list[dict[str, Any]]:
    """Legend entries for the cadence types found, in CRIM's order and colours."""
    from crim_intervals.sorting_lists import cadence_type_colors, cadence_type_order

    present = set(types_seen) - {_UNCLASSIFIED}
    type_order = [
        t for t in ordered_with_extras(cadence_type_order, present) if t in present
    ]
    colours = crim_colours()
    groups = [
        {
            "label": cad_type,
            "color": cadence_type_colors.get(cad_type, colours[i % len(colours)]),
            "count": types_seen.count(cad_type),
        }
        for i, cad_type in enumerate(type_order)
    ]
    if _UNCLASSIFIED in types_seen:
        groups.append(
            {
                "label": _UNCLASSIFIED,
                "color": _UNCLASSIFIED_COLOUR,
                "count": types_seen.count(_UNCLASSIFIED),
            }
        )
    return groups


def _tone_order(tone_ordering: str | list[str]) -> tuple[str, list[str]]:
    from crim_intervals.sorting_lists import (
        cadence_progress_tone_order,
        cadence_tone_orders,
    )

    if isinstance(tone_ordering, str) and (
        tone_ordering.strip().lower() == DEFAULT_TONE_ORDER
    ):
        return DEFAULT_TONE_ORDER, list(cadence_progress_tone_order)
    try:
        return resolve_named_order(tone_ordering, cadence_tone_orders, "tone_ordering")
    except ValueError as error:
        raise ValueError(f"{error}, or '{DEFAULT_TONE_ORDER}'") from error


def _build_cadence_progress_payload(
    filename: str | None,
    filenames: list[str] | None,
    tone_ordering: str | list[str],
) -> dict[str, Any]:
    import pandas as pd

    order_name, tone_order = _tone_order(tone_ordering)
    scores = load_scores(filename, filenames)
    multi = len(scores) > 1

    tables = []
    panels: list[dict[str, Any]] = []
    tones_seen: list[str] = []
    types_seen: list[str] = []
    notes: list[str] = []
    for score in scores:
        cadences = piece_cadences(score)
        tables.append(cadences)
        toned = cadences.dropna(subset=["Tone"])
        if toned.empty:
            notes.append(f"{score.filename}: no cadences with a tone")
            continue
        points = [
            cadence_point(row, score.title if multi else None)
            for _, row in toned.iterrows()
        ]
        tones_seen.extend(p["y"] for p in points)
        types_seen.extend(p["group"] for p in points)
        panels.append(
            {
                "id": score.filename,
                "label": score.title if multi else None,
                "filename": score.filename,
                "points": points,
            }
        )

    if not panels:
        raise ValueError(
            "No cadences with a tone were found in: "
            + ", ".join(score.filename for score in scores)
        )
    notes += cadence_exclusion_notes(
        pd.concat(tables), require_type=False, require_tone=True
    )

    # Tones run bottom to top in this order; only tones with cadences.
    present_tones = set(tones_seen)
    categories = [
        t for t in ordered_with_extras(tone_order, tones_seen) if t in present_tones
    ]
    groups = cadence_type_groups(types_seen)

    if order_name == DEFAULT_TONE_ORDER:
        tone_setting = None
    elif order_name == "custom":
        tone_setting = "custom tone order"
    else:
        tone_setting = f"tone order: {order_name}"

    return {
        "chart": "progress",
        "title": f"Progress of Cadences in {chart_title_label(scores)}",
        "settings": settings_line(
            [
                f"{len(tones_seen)} cadences",
                tone_setting,
                f"{len(scores)} pieces" if multi else None,
            ]
        ),
        "notes": notes,
        "filename": scores[0].filename,
        "filenames": [score.filename for score in scores],
        "score_count": len(scores),
        "scores": [
            {"filename": s.filename, "title": s.title, "composer": s.composer}
            for s in scores
        ],
        "tone_ordering": order_name.lower(),
        "x_label": "Progress through the piece",
        "y_label": "Tone",
        "categories": categories,
        "group_label": "Cadence Type",
        "groups": groups,
        "marker_size": "large" if not multi else "medium",
        "panels": panels,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for panel in payload["panels"]:
        if panel["label"]:
            lines.append(f"{panel['label']}:")
        for point in sorted(panel["points"], key=lambda p: p["x"]):
            where = point["tooltip"].splitlines()[-1]
            lines.append(
                f"- {point['x'] * 100:.0f}% ({where}): {point['group']} on {point['y']}"
            )
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_cadence_progress(
    filename: str | None = None,
    filenames: list[str] | None = None,
    tone_ordering: str | list[str] = DEFAULT_TONE_ORDER,
) -> ToolResult:
    """Plot where each cadence falls in one or more MEI scores, by tone and type.

    Cadences come from CRIM Intervals' ``ImportedPiece.cadences`` (designed
    for Renaissance vocal polyphony, such as the Morley canzonets). As in
    CRIM's ``visualizations.cadence_progress``, the x axis is progress through
    the piece (0 = start, 1 = end), the y axis is the cadence tone, and each
    dot is coloured by cadence type using
    ``crim_intervals.sorting_lists.cadence_type_colors`` (evaded and
    abandoned forms are lighter tints of their family's colour). Several
    pieces get one row each, since progress is measured within each piece.
    Hovering shows the measure and beat. Cadences with no tone are left out,
    and the result says how many.

    Args:
        filename: One MEI file.
        filenames: Several MEI files, one row per piece.
        tone_ordering: Order of tones from the bottom of the y axis up.
            ``"flats_to_sharps"`` (default) is CRIM's
            ``sorting_lists.cadence_progress_tone_order`` (E-, B-, F, C, G,
            D, A, E, B, F#), so flat-side tones sit low and sharp-side tones
            high. ``"diatonic"``, ``"fifths"``, ``"thirds"`` and
            ``"chromatic"`` use ``sorting_lists.cadence_tone_orders``, and a
            custom list in music21 spelling also works. Only tones with
            cadences are shown; tones not in the order are added at the top.
    """
    payload = _build_cadence_progress_payload(
        filename=filename, filenames=filenames, tone_ordering=tone_ordering
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
