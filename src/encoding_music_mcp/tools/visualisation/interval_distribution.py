"""Melodic or harmonic interval bar chart, following the CRIM Intervals tutorials.

The recipe is the one in CRIM's tutorials 06 (Melodic Intervals) and 07
(Harmonic Intervals): ``piece.melodic()`` or ``piece.harmonic()``, voices
numbered with ``numberParts``, intervals counted per voice (or voice pair),
and the x axis ordered with ``sorting_lists.sort_interval_values``.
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

__all__ = ["plot_interval_distribution"]

INTERVAL_TYPES = ("melodic", "harmonic")
# CRIM's `kind` codes for melodic() and harmonic().
KIND_OPTIONS = ("q", "d", "c", "z")
_KIND_LABELS = {
    "q": "with quality",
    "d": "diatonic",
    "c": "chromatic",
    "z": "zero-based",
}
_X_LABELS = {
    "q": "Interval",
    "d": "Interval (diatonic)",
    "c": "Interval (semitones)",
    "z": "Interval (zero-based diatonic)",
}


def _build_interval_payload(
    filename: str | None,
    filenames: list[str] | None,
    interval_type: str,
    kind: str,
    compound: bool,
    directed: bool,
    include_rests: bool,
    group_by: str,
    layout: str,
    percent: bool,
    interval_order: list[str] | None,
) -> dict[str, Any]:
    from crim_intervals.sorting_lists import sort_interval_values

    interval_type = resolve_option(interval_type, INTERVAL_TYPES, "interval_type")
    kind = resolve_option(kind, KIND_OPTIONS, "kind")
    group_by = resolve_option(group_by, GROUP_BY_OPTIONS, "group_by")
    layout = resolve_option(layout, LAYOUT_OPTIONS, "layout")
    scores = load_scores(filename, filenames)

    bars = BarCounts(
        group_by, "All voices" if interval_type == "melodic" else "All voice pairs"
    )
    for score in scores:
        piece = score.piece
        if interval_type == "melodic":
            table = piece.melodic(kind=kind, compound=compound, directed=directed)
        else:
            table = piece.harmonic(kind=kind, compound=compound, directed=directed)
        table = piece.numberParts(table)
        for column in table.columns:
            values = table[column].dropna().astype(str).str.strip()
            values = values[~values.isin(["", "-"])]
            if not include_rests:
                values = values[values != "Rest"]
            bars.add(score, column, values)

    if not bars.counts:
        raise ValueError(
            f"No {interval_type} intervals found in: "
            + ", ".join(score.filename for score in scores)
        )

    notes: list[str] = []
    if interval_order:
        categories, notes = custom_order(
            interval_order, bars.values_seen, "interval", "interval_order"
        )
    else:
        categories = sort_interval_values(bars.values_seen, include_rests=include_rests)
    series, value_max, grand_total = bars.series(categories, percent, layout)

    what = "Melodic" if interval_type == "melodic" else "Harmonic"
    series_label = {
        "voice": "Voices" if interval_type == "melodic" else "Voice pairs",
        "title": "Pieces",
        "composer": "Composers",
        "none": "All",
    }[group_by]
    interval_setting = ", ".join(
        [
            _KIND_LABELS[kind],
            "directed" if directed else "undirected",
            "compound" if compound else "simple",
        ]
    )

    return {
        "chart": "bar",
        "title": f"Distribution of {what} Intervals in {chart_title_label(scores)}",
        "settings": settings_line(
            [
                f"{interval_type}: {interval_setting}",
                "rests included" if include_rests else None,
                percent_setting(percent, layout, "intervals"),
                f"{grand_total} intervals",
                "custom interval order" if interval_order else None,
                f"{len(scores)} pieces" if len(scores) > 1 else None,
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
        "interval_type": interval_type,
        "kind": kind,
        "compound": compound,
        "directed": directed,
        "include_rests": include_rests,
        "percent": percent,
        "group_by": group_by,
        "layout": layout,
        "categories": categories,
        "x_label": _X_LABELS[kind],
        "y_label": "Percent of intervals" if percent else "Number of intervals",
        "value_format": "percent" if percent else "count",
        "value_max": value_max,
        "count_label": "intervals",
        "series_label": series_label,
        "color_by": "series",
        "category_colors": {},
        "series": series,
    }


def plot_interval_distribution(
    filename: str | None = None,
    filenames: list[str] | None = None,
    interval_type: str = "melodic",
    kind: str = "q",
    compound: bool = True,
    directed: bool = True,
    include_rests: bool = False,
    group_by: str = "voice",
    layout: str = "stacked",
    percent: bool = False,
    interval_order: list[str] | None = None,
) -> ToolResult:
    """Plot a bar chart of melodic or harmonic intervals for MEI scores.

    Follows the interval charts in the CRIM Intervals tutorials (06 Melodic
    Intervals, 07 Harmonic Intervals). Intervals come from
    ``ImportedPiece.melodic`` or ``ImportedPiece.harmonic``, with voices
    numbered from the top staff ('1' = highest; harmonic voice pairs such as
    '2_1'). The x axis runs from the largest descending (or, for harmonic
    intervals, voice-crossing) interval, through the unison, to the largest
    ascending one, using ``crim_intervals.sorting_lists.sort_interval_values``.
    Colours are CRIM's shared palette, so each voice matches the other charts.

    Args:
        filename: One MEI file.
        filenames: Several MEI files, combined into one corpus chart.
        interval_type: ``"melodic"`` (default; within each voice) or
            ``"harmonic"`` (between each pair of voices).
        kind: Interval spelling, as in CRIM: ``"q"`` (default, with quality,
            e.g. m3, P5), ``"d"`` (diatonic, e.g. 3, 5), ``"c"`` (chromatic,
            in semitones) or ``"z"`` (zero-based diatonic).
        compound: True (default) keeps compound intervals (e.g. 10ths);
            False reduces them to within an octave.
        directed: True (default) keeps direction (ascending vs descending,
            or voice crossing); False ignores it.
        include_rests: Count 'Rest' as a category (default False).
        group_by: One colour per ``"voice"`` (default; voice or voice pair),
            ``"title"`` (compare pieces), ``"composer"``, or ``"none"`` (all
            voices together).
        layout: ``"stacked"`` (default; one bar per interval, stacked by
            group, as in CRIM's combined chart), ``"grouped"`` (side by side)
            or ``"facet"`` (a small chart per group, as in CRIM's voice
            facets).
        percent: False (default) shows counts. True shows percentages: of all
            intervals for ``"stacked"``, or of each group's own intervals for
            ``"grouped"`` and ``"facet"`` (best for comparing pieces).
        interval_order: Show only these intervals, in this order, e.g.
            ``["-M2", "-m2", "m2", "M2"]``. The result notes any left out.
    """
    payload = _build_interval_payload(
        filename=filename,
        filenames=filenames,
        interval_type=interval_type,
        kind=kind,
        compound=compound,
        directed=directed,
        include_rests=include_rests,
        group_by=group_by,
        layout=layout,
        percent=percent,
        interval_order=interval_order,
    )
    return ToolResult(
        content=[TextContent(type="text", text=bar_text_summary(payload))],
        structured_content=payload,
    )
