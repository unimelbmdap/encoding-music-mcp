"""Cadence type or tone bar chart, modelled on CRIM's ``visualizations.cadence_bar_chart``."""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._cadence_common import (
    GROUP_BY_OPTIONS,
    GROUP_LABELS,
    cadence_exclusion_notes,
    group_label,
    piece_cadences,
)
from ._crim_chart_common import (
    chart_title_label,
    crim_colours,
    load_scores,
    ordered_with_extras,
    resolve_named_order,
    resolve_option,
    settings_line,
)

__all__ = ["plot_cadence_bar_chart"]

# What each bar counts: CRIM's `by` choices 'CadType' and 'Tone'.
BY_OPTIONS = ("type", "tone")
_BY_COLUMNS = {"type": "CadType", "tone": "Tone"}

# Names of crim_intervals.sorting_lists.cadence_tone_orders, kept literal so
# the docstring works without importing CRIM; a test checks they stay in sync.
CADENCE_TONE_ORDER_NAMES = ("Diatonic", "Fifths", "Thirds", "Chromatic")

# CRIM's chart title uses the column name ('by Title', 'by Composer').
_GROUP_TITLES = {"title": "Title", "composer": "Composer", "final": "Final"}


def _build_cadence_bar_payload(
    filename: str | None,
    filenames: list[str] | None,
    by: str,
    percent: bool,
    group_by: str,
    tone_ordering: str | list[str],
) -> dict[str, Any]:
    import pandas as pd
    from crim_intervals.sorting_lists import (
        cadence_tone_orders,
        cadence_type_colors,
        cadence_type_order,
    )

    by = resolve_option(by, BY_OPTIONS, "by")
    group_by = resolve_option(group_by, GROUP_BY_OPTIONS, "group_by")
    order_name, tone_order = resolve_named_order(
        tone_ordering, cadence_tone_orders, "tone_ordering"
    )
    column = _BY_COLUMNS[by]
    scores = load_scores(filename, filenames)

    # CRIM drops rows with no CadType first, then (for tones) rows with no Tone.
    counts: dict[str, dict[str, int]] = {}
    group_files: dict[str, list[str]] = {}
    values_seen: list[str] = []
    tables = []
    notes: list[str] = []
    for score in scores:
        cadences = piece_cadences(score, include_final=group_by == "final")
        tables.append(cadences)
        kept = cadences.dropna(subset=["CadType"])
        if by == "tone":
            kept = kept.dropna(subset=["Tone"])
        if kept.empty:
            notes.append(f"{score.filename}: no cadences to show")
            continue
        label = group_label(score, group_by, cadences)
        group = counts.setdefault(label, {})
        group_files.setdefault(label, []).append(score.filename)
        for value in kept[column].astype(str):
            group[value] = group.get(value, 0) + 1
            values_seen.append(value)

    if not counts:
        raise ValueError(
            "No cadences to plot in: " + ", ".join(score.filename for score in scores)
        )
    notes += cadence_exclusion_notes(
        pd.concat(tables), require_type=True, require_tone=by == "tone"
    )

    # Only categories with cadences, in CRIM's order plus any extras.
    present = set(values_seen)
    order = cadence_type_order if by == "type" else tone_order
    categories = [c for c in ordered_with_extras(order, values_seen) if c in present]

    colours = crim_colours()
    series: list[dict[str, Any]] = []
    value_max = 0.0
    for index, (label, group) in enumerate(counts.items()):
        total = sum(group.values())
        category_counts = [group.get(category, 0) for category in categories]
        values = (
            [count / total for count in category_counts]
            if percent
            else [float(count) for count in category_counts]
        )
        value_max = max(value_max, max(values, default=0.0))
        series.append(
            {
                "id": label.lower().replace(" ", "-"),
                "label": label,
                "color": colours[index % len(colours)],
                "values": values,
                "counts": category_counts,
                "total": total,
                "filenames": group_files[label],
            }
        )

    # One group shown by type: colour each bar by cadence type (as in CRIM).
    single = len(series) == 1
    color_by = "category" if single and by == "type" else "series"
    category_colors = (
        {
            category: cadence_type_colors.get(category, colours[i % len(colours)])
            for i, category in enumerate(categories)
        }
        if color_by == "category"
        else {}
    )

    what = "Cadence Types" if by == "type" else "Cadence Tones"
    if single and group_by == "title":
        title = f"{what} in {chart_title_label(scores)}"
    else:
        title = f"{what} by {_GROUP_TITLES[group_by]}"
    shown = sum(entry["total"] for entry in series)
    tone_setting = None
    if by == "tone":
        tone_setting = (
            f"tone order: {order_name}"
            if order_name != "custom"
            else "custom tone order"
        )

    return {
        "chart": "bar",
        "title": title,
        "settings": settings_line(
            [
                "percent of each group's cadences" if percent else "number of cadences",
                f"{shown} cadences",
                tone_setting,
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
        "by": by,
        "percent": percent,
        "group_by": group_by,
        "tone_ordering": order_name.lower(),
        "layout": "grouped",
        "categories": categories,
        "x_label": "Cadence Type" if by == "type" else "Tone",
        "y_label": "Percent of cadences" if percent else "Number of cadences",
        "value_format": "percent" if percent else "count",
        "value_max": value_max,
        "count_label": "cadences",
        "series_label": GROUP_LABELS[group_by],
        "color_by": color_by,
        "category_colors": category_colors,
        "series": series,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for entry in payload["series"]:
        parts = []
        for category, value, count in zip(
            payload["categories"], entry["values"], entry["counts"], strict=True
        ):
            if not count:
                continue
            if payload["percent"]:
                parts.append(f"{category} {value * 100:.1f}% ({count})")
            else:
                parts.append(f"{category} {count}")
        lines.append(f"- {entry['label']}: " + ", ".join(parts))
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_cadence_bar_chart(
    filename: str | None = None,
    filenames: list[str] | None = None,
    by: str = "type",
    percent: bool = True,
    group_by: str = "title",
    tone_ordering: str | list[str] = "diatonic",
) -> ToolResult:
    """Plot a grouped bar chart of cadence types or cadence tones for MEI scores.

    Cadences come from CRIM Intervals' ``ImportedPiece.cadences`` (designed
    for Renaissance vocal polyphony, such as the Morley canzonets). There is
    one bar per group in each category, as in CRIM's
    ``visualizations.cadence_bar_chart``. Cadence types follow
    ``crim_intervals.sorting_lists.cadence_type_order``. With a single group
    shown by type, each bar takes its cadence type's colour from
    ``sorting_lists.cadence_type_colors``. Cadences CRIM could not classify
    are left out, and the result says how many.

    Args:
        filename: One MEI file.
        filenames: Several MEI files to compare on one chart.
        by: ``"type"`` (default) counts cadence types, such as Authentic or
            Evaded Clausula Vera. ``"tone"`` counts cadence tones; evaded and
            abandoned cadences without a tone are then left out.
        percent: True (default) shows each bar as a percentage of its group's
            cadences, so pieces of different lengths can be compared. False
            shows the number of cadences.
        group_by: One bar colour per ``"title"`` (default, each piece),
            ``"composer"`` or ``"final"`` (each piece's final, so pieces
            sharing a final are combined).
        tone_ordering: Order of tones on the x axis when ``by="tone"``, from
            ``crim_intervals.sorting_lists.cadence_tone_orders``:
            ``"diatonic"`` (default), ``"fifths"``, ``"thirds"`` or
            ``"chromatic"``. A custom list in music21 spelling (e.g.
            ``["D", "A", "F", "C", "G"]``) also works. Only tones that have
            cadences are shown; tones not in the order are added at the end.
    """
    payload = _build_cadence_bar_payload(
        filename=filename,
        filenames=filenames,
        by=by,
        percent=percent,
        group_by=group_by,
        tone_ordering=tone_ordering,
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
