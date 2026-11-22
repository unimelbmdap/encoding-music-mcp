"""Cadence tone radar chart, modelled on CRIM's ``visualizations.cadence_radar``."""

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

__all__ = ["plot_cadence_radar"]

# Names of crim_intervals.sorting_lists.cadence_tone_orders, kept literal so
# the docstring works without importing CRIM; a test checks they stay in sync.
CADENCE_TONE_ORDER_NAMES = ("Diatonic", "Fifths", "Thirds", "Chromatic")


def _build_cadence_radar_payload(
    filename: str | None,
    filenames: list[str] | None,
    tone_ordering: str | list[str],
    group_by: str,
    limit_to_active: bool,
) -> dict[str, Any]:
    import pandas as pd
    from crim_intervals.sorting_lists import cadence_tone_orders

    order_name, order = resolve_named_order(
        tone_ordering, cadence_tone_orders, "tone_ordering"
    )
    group_by = resolve_option(group_by, GROUP_BY_OPTIONS, "group_by")
    scores = load_scores(filename, filenames)

    # (group label, tone) -> count, keeping groups in order of first appearance
    counts: dict[str, dict[str, int]] = {}
    group_files: dict[str, list[str]] = {}
    tones_seen: list[str] = []
    notes: list[str] = []
    tables = []

    for score in scores:
        cadences = piece_cadences(score, include_final=group_by == "final")
        tables.append(cadences)
        toned = cadences.dropna(subset=["Tone"])
        if toned.empty:
            notes.append(f"{score.filename}: no cadences with a tone")
            continue
        label = group_label(score, group_by, cadences)
        group = counts.setdefault(label, {})
        group_files.setdefault(label, []).append(score.filename)
        for tone in toned["Tone"].astype(str):
            group[tone] = group.get(tone, 0) + 1
            tones_seen.append(tone)

    if not counts:
        raise ValueError(
            "No cadences with a tone were found in: "
            + ", ".join(score.filename for score in scores)
        )

    tones = ordered_with_extras(order, tones_seen)
    if limit_to_active:
        present = set(tones_seen)
        tones = [tone for tone in tones if tone in present]

    colours = crim_colours()
    series: list[dict[str, Any]] = []
    radial_max = 0.0
    toned_cadences = 0
    for index, (label, group) in enumerate(counts.items()):
        total = sum(group.values())
        toned_cadences += total
        tone_counts = [group.get(tone, 0) for tone in tones]
        values = [count / total for count in tone_counts]
        radial_max = max(radial_max, max(values, default=0.0))
        series.append(
            {
                "id": label.lower().replace(" ", "-"),
                "label": label,
                "color": colours[index % len(colours)],
                "values": values,
                "counts": tone_counts,
                "total": total,
                "filenames": group_files[label],
            }
        )

    label = chart_title_label(scores)
    notes += cadence_exclusion_notes(
        pd.concat(tables), require_type=False, require_tone=True
    )
    return {
        "chart": "radar",
        "title": f"Cadence Tones in {label}",
        "settings": settings_line(
            [
                f"{toned_cadences} cadences",
                f"tone order: {order_name}"
                if order_name != "custom"
                else "custom tone order",
                "all tones" if not limit_to_active else None,
                f"grouped by {group_by}" if group_by != "title" else None,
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
        "tone_ordering": order_name.lower(),
        "group_by": group_by,
        "limit_to_active": limit_to_active,
        "categories": tones,
        "radial_max": radial_max,
        "value_format": "percent",
        "count_label": "cadences",
        "series_label": GROUP_LABELS[group_by],
        "series": series,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for entry in payload["series"]:
        parts = [
            f"{tone} {value * 100:.1f}% ({count})"
            for tone, value, count in zip(
                payload["categories"], entry["values"], entry["counts"], strict=True
            )
            if count
        ]
        lines.append(f"- {entry['label']}: " + ", ".join(parts))
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_cadence_radar(
    filename: str | None = None,
    filenames: list[str] | None = None,
    tone_ordering: str | list[str] = "diatonic",
    group_by: str = "title",
    limit_to_active: bool = True,
) -> ToolResult:
    """Plot a radar chart of cadence tones for one or more MEI scores.

    Cadences come from CRIM Intervals' ``ImportedPiece.cadences`` (designed
    for Renaissance vocal polyphony, such as the Morley canzonets). Each spoke
    is a cadence tone, and each polygon shows what percentage of a group's
    cadences fall on each tone, as in CRIM's ``visualizations.cadence_radar``.
    Cadences with no tone (unclassified, or evaded or abandoned without a
    goal tone) are left out, and the result says how many.

    Args:
        filename: One MEI file.
        filenames: Several MEI files to compare on one chart.
        tone_ordering: Order of tones around the circle, from
            ``crim_intervals.sorting_lists.cadence_tone_orders``:
            ``"diatonic"`` (default), ``"fifths"``, ``"thirds"`` or
            ``"chromatic"``. A custom list in music21 spelling (e.g.
            ``["D", "A", "F", "C", "G"]``) also works. Tones found but not in
            the order are added at the end.
        group_by: One polygon per ``"title"`` (default, each piece),
            ``"composer"`` or ``"final"`` (each piece's final, so pieces
            sharing a final are combined). Cadences are counted within a
            group before percentages are taken.
        limit_to_active: Show only tones that have cadences (default True);
            False shows every tone in the chosen order.
    """
    payload = _build_cadence_radar_payload(
        filename=filename,
        filenames=filenames,
        tone_ordering=tone_ordering,
        group_by=group_by,
        limit_to_active=limit_to_active,
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
