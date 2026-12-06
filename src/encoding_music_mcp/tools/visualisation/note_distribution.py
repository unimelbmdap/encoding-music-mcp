"""Note (pitch) bar chart, following the CRIM Intervals visualization guide.

The recipe is the one in CRIM's tutorial 17 ("Bar Graphs of Notes in Each
Voice"): ``piece.notes()``, counted per voice, with pitches ordered from low
to high by ``sorting_lists.sort_pitch_values``. Optionally each note is
weighted by its duration, as ``ImportedPiece.note_weights`` does.
"""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._bar_common import (
    GROUP_BY_OPTIONS,
    LAYOUT_OPTIONS,
    BarCounts,
    bar_text_summary,
    custom_order,
    percent_setting,
)
from ._crim_chart_common import (
    chart_title_label,
    load_scores,
    resolve_option,
    settings_line,
)

__all__ = ["plot_note_distribution"]

# Named orders from crim_intervals.sorting_lists.
PITCH_ORDER_OPTIONS = ("pitch", "recta")
_PITCH_ORDER_SETTINGS = {"pitch": "pitch order", "recta": "musica recta order"}


def _build_note_payload(
    filename: str | None,
    filenames: list[str] | None,
    include_rests: bool,
    weight_by_duration: bool,
    combine_unisons: bool,
    group_by: str,
    layout: str,
    percent: bool,
    pitch_order: str | list[str],
) -> dict[str, Any]:
    from crim_intervals.sorting_lists import (
        pitch_order as crim_pitch_order,
        recta_order,
        sort_pitch_values,
    )

    group_by = resolve_option(group_by, GROUP_BY_OPTIONS, "group_by")
    layout = resolve_option(layout, LAYOUT_OPTIONS, "layout")
    order_name = (
        "custom"
        if isinstance(pitch_order, list)
        else resolve_option(pitch_order, PITCH_ORDER_OPTIONS, "pitch_order")
    )
    scores = load_scores(filename, filenames)

    bars = BarCounts(group_by, "All voices")
    for score in scores:
        piece = score.piece
        notes = piece.notes(combineUnisons=combine_unisons)
        durations = piece.numberParts(piece.durations(df=notes))
        notes = piece.numberParts(notes)
        for column in notes.columns:
            pairs = notes[[column]].join(
                durations[[column]], lsuffix="_note", rsuffix="_dur"
            )
            pairs.columns = ["note", "dur"]
            pairs = pairs.dropna(subset=["note"])
            pairs["note"] = pairs["note"].astype(str).str.strip()
            if not include_rests:
                pairs = pairs[pairs["note"] != "Rest"]
            weights = pairs["dur"].astype(float) if weight_by_duration else None
            bars.add(score, column, pairs["note"], weights)

    if not bars.counts:
        raise ValueError(
            "No notes found in: " + ", ".join(score.filename for score in scores)
        )

    notes_out: list[str] = []
    if order_name == "custom":
        categories, notes_out = custom_order(
            pitch_order, bars.values_seen, "pitch", "pitch_order"
        )
    else:
        order = crim_pitch_order if order_name == "pitch" else recta_order
        categories = sort_pitch_values(
            list(dict.fromkeys(bars.values_seen)),
            order=order,
            include_rests=include_rests,
        )
        lookup = set(order) | {o.replace("-", "b") for o in order}
        outside = [c for c in categories if c not in lookup and c != "Rest"]
        if outside:
            notes_out.append(
                f"Not in CRIM's {_PITCH_ORDER_SETTINGS[order_name]}, so placed at "
                "the end: " + ", ".join(outside)
            )
    series, value_max, grand_total = bars.series(categories, percent, layout)

    unit = "quarter notes" if weight_by_duration else "notes"
    if not weight_by_duration:
        measure_setting = percent_setting(percent, layout, "notes")
    elif not percent:
        measure_setting = "duration in quarter notes"
    elif layout == "stacked":
        measure_setting = "percent of total duration"
    else:
        measure_setting = "percent of each group's duration"
    if percent:
        y_label = "Percent of time" if weight_by_duration else "Percent of notes"
    else:
        y_label = (
            "Duration (quarter notes)" if weight_by_duration else "Number of notes"
        )
    order_setting = (
        "custom pitch order"
        if order_name == "custom"
        else _PITCH_ORDER_SETTINGS[order_name]
    )

    return {
        "chart": "bar",
        "title": f"Distribution of Notes in {chart_title_label(scores)}",
        "settings": settings_line(
            [
                "weighted by duration" if weight_by_duration else "counting notes",
                "unisons combined" if combine_unisons else None,
                "rests included" if include_rests else None,
                measure_setting,
                f"{grand_total} {unit}",
                order_setting if order_name != "pitch" else None,
                f"{len(scores)} pieces" if len(scores) > 1 else None,
            ]
        ),
        "notes": notes_out,
        "filename": scores[0].filename,
        "filenames": [score.filename for score in scores],
        "score_count": len(scores),
        "scores": [
            {"filename": s.filename, "title": s.title, "composer": s.composer}
            for s in scores
        ],
        "include_rests": include_rests,
        "weight_by_duration": weight_by_duration,
        "combine_unisons": combine_unisons,
        "pitch_order": order_name,
        "percent": percent,
        "group_by": group_by,
        "layout": layout,
        "categories": categories,
        "x_label": "Note",
        "y_label": y_label,
        "value_format": "percent" if percent else "count",
        "value_max": value_max,
        "count_label": unit,
        "series_label": {
            "voice": "Voices",
            "title": "Pieces",
            "composer": "Composers",
            "none": "All",
        }[group_by],
        "color_by": "series",
        "category_colors": {},
        "series": series,
    }


def plot_note_distribution(
    filename: str | None = None,
    filenames: list[str] | None = None,
    include_rests: bool = False,
    weight_by_duration: bool = False,
    combine_unisons: bool = False,
    group_by: str = "voice",
    layout: str = "stacked",
    percent: bool = False,
    pitch_order: str | list[str] = "pitch",
) -> ToolResult:
    """Plot a bar chart of the notes (pitch with octave) in MEI scores.

    Follows "Bar Graphs of Notes in Each Voice" in the CRIM Intervals
    visualization guide. Notes come from ``ImportedPiece.notes``, with voices
    numbered from the top staff ('1' = highest), and pitches run from low to
    high using ``crim_intervals.sorting_lists.sort_pitch_values``. Colours
    are CRIM's shared palette, so each voice matches the other charts. For
    pitch classes without octave, use ``plot_weighted_note_distribution``.

    Args:
        filename: One MEI file.
        filenames: Several MEI files, combined into one corpus chart.
        include_rests: Count 'Rest' as a category (default False).
        weight_by_duration: False (default) counts each note once. True adds
            up durations in quarter notes instead, so long notes count for
            more (as ``ImportedPiece.note_weights`` does for pitch classes).
        combine_unisons: Treat repeated notes of the same pitch as one note
            (CRIM's ``notes(combineUnisons=True)``). Default False.
        group_by: One colour per ``"voice"`` (default), ``"title"`` (compare
            pieces), ``"composer"``, or ``"none"`` (all voices together).
        layout: ``"stacked"`` (default; one bar per pitch, stacked by group,
            as in CRIM's combined chart), ``"grouped"`` (side by side) or
            ``"facet"`` (a small chart per group, as in CRIM's voice facets).
        percent: False (default) shows counts (or durations). True shows
            percentages: of the whole for ``"stacked"``, or of each group's
            own total for ``"grouped"`` and ``"facet"``.
        pitch_order: Order of the x axis, low to high: ``"pitch"`` (default,
            ``sorting_lists.pitch_order``, the full chromatic gamut C2-C6) or
            ``"recta"`` (``sorting_lists.recta_order``, musica recta pitches
            only; others go at the end). A list of pitches (e.g.
            ``["D4", "E4", "F4", "G4"]``) shows only those, in that order.
    """
    payload = _build_note_payload(
        filename=filename,
        filenames=filenames,
        include_rests=include_rests,
        weight_by_duration=weight_by_duration,
        combine_unisons=combine_unisons,
        group_by=group_by,
        layout=layout,
        percent=percent,
        pitch_order=pitch_order,
    )
    return ToolResult(
        content=[TextContent(type="text", text=bar_text_summary(payload))],
        structured_content=payload,
    )
