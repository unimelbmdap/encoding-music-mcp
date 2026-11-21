"""Weighted note-distribution radar plot for one or more MEI scores.

The weights come from CRIM Intervals (``ImportedPiece.note_weights``), and the
pitch-class orders come from ``crim_intervals.sorting_lists``, so results match
CRIM notebooks. Only the drawing is done here: the payload is rendered by the
``ui://weighted-note-distribution/view.html`` SVG app rather than CRIM's Plotly
``radar_note_plot``, which MCP clients cannot display.
"""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ..helpers import get_mei_filepath
from ..intervals import _load_crim_score
from ..metadata import get_mei_metadata
from .melodic_ngram_heatmap import _resolve_filenames, _score_label

__all__ = ["plot_weighted_note_distribution"]

# Names of crim_intervals.sorting_lists.note_pitch_class_orders. Kept as a
# literal so the tool docstring and validation work without importing CRIM at
# server bootstrap; tests check that it stays in sync with CRIM.
PITCH_CLASS_ORDER_NAMES = ("Fifths", "Chromatic", "Diatonic")

# Polygon groupings. "title", "composer" and "final" follow the
# `color_grouping` column choices of CRIM's radar_note_plot; "staff" splits
# each score into one polygon per CRIM part.
GROUP_BY_OPTIONS = ("title", "composer", "final", "staff")

_REST = "Rest"
_TRACE_COLOURS = [
    "#d9485f",
    "#2b6cb0",
    "#d97706",
    "#1f8a70",
    "#7c3aed",
    "#475569",
]


def _resolve_order(pitch_class_order: str | list[str]) -> tuple[str, list[str]]:
    """Return (display name, ordered pitch classes) from CRIM's sorting lists."""
    if isinstance(pitch_class_order, list):
        if not pitch_class_order:
            raise ValueError("pitch_class_order list must not be empty")
        return "custom", [str(item) for item in pitch_class_order]

    from crim_intervals.sorting_lists import note_pitch_class_orders

    lookup = {name.lower(): name for name in note_pitch_class_orders}
    name = lookup.get(pitch_class_order.strip().lower())
    if name is None:
        options = ", ".join(f"'{key.lower()}'" for key in note_pitch_class_orders)
        raise ValueError(
            f"pitch_class_order must be one of {options}, or a list of pitch classes"
        )
    return name.lower(), list(note_pitch_class_orders[name])


def _resolve_group_by(group_by: str, group_by_staff: bool) -> str:
    """Validate the grouping, honouring the older ``group_by_staff`` flag."""
    if group_by_staff:
        return "staff"
    resolved = group_by.strip().lower()
    if resolved not in GROUP_BY_OPTIONS:
        options = ", ".join(f"'{option}'" for option in GROUP_BY_OPTIONS)
        raise ValueError(f"group_by must be one of {options}")
    return resolved


def _pitched_note_count(piece: Any) -> dict[str, int]:
    """Count sounded (non-rest) note events in each CRIM part."""
    notes = piece.notes()
    return {
        str(column): int((notes[column].notna() & (notes[column] != _REST)).sum())
        for column in notes.columns
    }


def _score_weight_groups(
    piece: Any,
    score_label: str,
    composer: str | None,
    group_by: str,
    include_rests: bool,
) -> list[tuple[str, dict[str, float], int]]:
    """Return (group label, pitch-class weights, note count) for one score."""
    note_count = sum(_pitched_note_count(piece).values())

    if group_by == "staff":
        from crim_intervals.sorting_lists import extract_letter

        notes = piece.notes()
        durations = piece.durations(df=notes)
        counts = _pitched_note_count(piece)
        groups = []
        for index, column in enumerate(notes.columns, start=1):
            pairs = (
                notes[column]
                .to_frame("note")
                .join(durations[column].rename("dur"))
                .dropna()
            )
            pairs["pitch_class"] = pairs["note"].map(
                lambda value: extract_letter(value, include_rests=include_rests)
            )
            pairs = pairs.dropna(subset=["pitch_class"])
            weights = pairs.groupby("pitch_class")["dur"].sum().astype(float)
            groups.append(
                (
                    f"{score_label} - Staff {index}",
                    weights.to_dict(),
                    counts[str(column)],
                )
            )
        return groups

    weights_df = piece.note_weights(
        include_rests=include_rests,
        include_final=group_by == "final",
    )
    weights = dict(
        zip(weights_df["pitch_class"], weights_df["count"].astype(float), strict=True)
    )
    if group_by == "composer":
        label = composer or "Unknown composer"
    elif group_by == "final":
        final = weights_df["final"].iloc[0] if len(weights_df) else None
        label = f"Final {final}" if final else "Final unknown"
    else:
        label = score_label
    return [(label, weights, note_count)]


def _ordered_categories(
    order: list[str],
    group_weights: dict[str, dict[str, float]],
    include_rests: bool,
    limit_to_active: bool,
) -> list[str]:
    """Order pitch classes like CRIM's radar_note_plot.

    Pitch classes found in the data but missing from the chosen order are
    added at the end, and 'Rest' (when included) comes last.
    """
    order = [pc for pc in order if pc != _REST]
    present = {
        pc
        for weights in group_weights.values()
        for pc, weight in weights.items()
        if weight > 0
    }
    extras = sorted(pc for pc in present if pc not in order and pc != _REST)
    base = [pc for pc in order if pc in present] if limit_to_active else order
    categories = base + extras
    if include_rests and (_REST in present or not limit_to_active):
        categories.append(_REST)
    return categories


def _build_weighted_note_payload(
    filename: str | None,
    filenames: list[str] | None,
    pitch_class_order: str | list[str],
    group_by: str,
    group_by_staff: bool,
    include_rests: bool,
    limit_to_active: bool,
) -> dict[str, Any]:
    """Compute grouped, duration-weighted pitch-class traces from CRIM."""
    resolved_filenames = _resolve_filenames(filename, filenames)
    order_name, order = _resolve_order(pitch_class_order)
    resolved_group_by = _resolve_group_by(group_by, group_by_staff)

    score_metadata: list[dict[str, Any]] = []
    group_weights: dict[str, dict[str, float]] = {}
    group_counts: dict[str, int] = {}
    group_files: dict[str, list[str]] = {}

    for score_filename in resolved_filenames:
        filepath = get_mei_filepath(score_filename)
        if not filepath.exists():
            raise FileNotFoundError(f"MEI file not found: {score_filename}")

        metadata = get_mei_metadata(score_filename)
        label = _score_label(score_filename, metadata)
        if resolved_group_by in {"title", "staff"} and any(
            entry["title"] == label for entry in score_metadata
        ):
            # Two files with the same title must not merge into one polygon.
            label = f"{label} ({score_filename})"
        composer = metadata.get("composer")
        score_metadata.append(
            {"filename": score_filename, "title": label, "composer": composer}
        )

        piece = _load_crim_score(filepath)
        for group_label, weights, note_count in _score_weight_groups(
            piece, label, composer, resolved_group_by, include_rests
        ):
            totals = group_weights.setdefault(group_label, {})
            for pitch_class, weight in weights.items():
                totals[pitch_class] = totals.get(pitch_class, 0.0) + weight
            group_counts[group_label] = group_counts.get(group_label, 0) + note_count
            group_files.setdefault(group_label, []).append(score_filename)

    sounding = {
        label: sum(w for pc, w in weights.items() if pc != _REST)
        for label, weights in group_weights.items()
    }
    if not group_weights or all(total == 0 for total in sounding.values()):
        raise ValueError(
            f"No sounding notes found in MEI file(s): {', '.join(resolved_filenames)}"
        )

    categories = _ordered_categories(
        order, group_weights, include_rests, limit_to_active
    )

    traces: list[dict[str, Any]] = []
    radial_max = 0.0
    for index, (label, weights) in enumerate(group_weights.items()):
        total_weight = sum(weights.values())
        raw = [weights.get(pc, 0.0) for pc in categories]
        values = [(weight / total_weight) if total_weight else 0.0 for weight in raw]
        radial_max = max(radial_max, max(values, default=0.0))
        traces.append(
            {
                "id": label.lower().replace(" ", "-"),
                "label": label,
                "color": _TRACE_COLOURS[index % len(_TRACE_COLOURS)],
                "values": values,
                "raw_weights_quarter_length": raw,
                "total_weight_quarter_length": total_weight,
                "note_count": group_counts[label],
                "filenames": group_files[label],
            }
        )

    if len(score_metadata) == 1:
        title = score_metadata[0]["title"]
        composer = score_metadata[0]["composer"]
    else:
        title = f"{len(score_metadata)} scores"
        composers = {entry["composer"] for entry in score_metadata if entry["composer"]}
        composer = ", ".join(sorted(composers)) if composers else None

    return {
        "filename": resolved_filenames[0],
        "filenames": resolved_filenames,
        "score_count": len(score_metadata),
        "scores": score_metadata,
        "title": title,
        "composer": composer,
        "pitch_class_order": order_name,
        "group_by": resolved_group_by,
        "group_by_staff": resolved_group_by == "staff",
        "include_rests": include_rests,
        "limit_to_active": limit_to_active,
        "categories": categories,
        "radial_max": radial_max,
        "traces": traces,
    }


def plot_weighted_note_distribution(
    filename: str | None = None,
    filenames: list[str] | None = None,
    pitch_class_order: str | list[str] = "fifths",
    group_by: str = "title",
    group_by_staff: bool = False,
    include_rests: bool = False,
    limit_to_active: bool = True,
) -> ToolResult:
    """Plot a duration-weighted pitch-class radar chart for one or more MEI scores.

    Weights come from CRIM Intervals' ``ImportedPiece.note_weights``: each
    pitch class is weighted by its total duration (in quarter notes, summed
    across voices), so sustained tones count more than brief passing notes.
    Pitch classes keep music21 spelling (``E-``, ``F#``; C# and D- stay
    distinct), and accidentals carried through a measure are applied. In a
    chord only the top note is counted, as in CRIM.

    Args:
        filename: One MEI file.
        filenames: Several MEI files to overlay on one chart.
        pitch_class_order: Order of pitch classes around the circle, taken
            from ``crim_intervals.sorting_lists.note_pitch_class_orders``:
            ``"fifths"`` (default, circle of fifths), ``"chromatic"`` or
            ``"diatonic"`` (naturals first, then flats, then sharps). A custom
            list in music21 spelling (e.g. ``["D", "A", "F", "C", "G"]``) also
            works. Pitch classes found but not in the order are added at the
            end.
        group_by: One polygon per ``"title"`` (default, each score),
            ``"composer"``, ``"final"`` (the piece's final, so pieces sharing
            a final are summed together) or ``"staff"`` (each voice of each
            score). Durations are summed within a group before scaling.
        group_by_staff: Older shortcut for ``group_by="staff"``.
        include_rests: Add a ``"Rest"`` spoke and scale over total time
            rather than sounding time only (default False).
        limit_to_active: Show only pitch classes that occur (default True);
            False shows every pitch class in the chosen order.
    """
    structured = _build_weighted_note_payload(
        filename=filename,
        filenames=filenames,
        pitch_class_order=pitch_class_order,
        group_by=group_by,
        group_by_staff=group_by_staff,
        include_rests=include_rests,
        limit_to_active=limit_to_active,
    )

    trace_count = len(structured["traces"])
    score_count = structured["score_count"]
    description = (
        f"Showing weighted note distribution for {score_count} score"
        f"{'' if score_count == 1 else 's'} with {trace_count} trace"
        f"{'' if trace_count == 1 else 's'} grouped by {structured['group_by']}, "
        f"in {structured['pitch_class_order']} order."
    )

    return ToolResult(
        content=[TextContent(type="text", text=description)],
        structured_content=structured,
    )
