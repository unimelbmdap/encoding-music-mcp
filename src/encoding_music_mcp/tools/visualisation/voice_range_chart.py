"""Weighted voice range chart, modelled on CRIM's ``visualizations.voice_range_chart``."""

from __future__ import annotations

from typing import Any

from fastmcp.tools import ToolResult
from mcp.types import TextContent

from ._crim_chart_common import (
    crim_colours,
    load_scores,
    resolve_option,
    settings_line,
)

__all__ = ["plot_voice_range_chart"]

# CRIM's piece_order choices; a list of titles (or filenames) also works.
PIECE_ORDER_OPTIONS = ("mass", "range", "alpha", "given")
_PIECE_ORDER_SETTINGS = {
    "mass": "models, then Mass movements",
    "range": "pieces by range",
    "alpha": "pieces alphabetical",
    "given": "pieces as given",
}
# A top_n this large keeps every pitch, giving each voice's full range.
_ALL_PITCHES = 10_000


def _normalise_final(final: str | None) -> str | None:
    """Accept 'g', 'Bb' or 'B-' and return CRIM's spelling ('G', 'B-')."""
    if final is None or not str(final).strip():
        return None
    text = str(final).strip()
    step, accidental = text[0].upper(), text[1:]
    return step + accidental.replace("b", "-").replace("♭", "-").replace("♯", "#")


def _voice_key(voice: str) -> tuple[int, int, str]:
    """Numbered voices first, in number order (as in CRIM)."""
    return (0, int(voice), voice) if voice.isdigit() else (1, 0, voice)


def _ps(note: str) -> float:
    from music21 import pitch

    return pitch.Pitch(note).ps


def _order_pieces(
    pieces: list[dict[str, Any]],
    piece_order: str | list[str],
    sort_voice: str,
    notes: list[str],
) -> tuple[list[dict[str, Any]], str]:
    """Order pieces top to bottom following CRIM's ``piece_order`` rules."""
    from crim_intervals.sorting_lists import _MASS_MOVEMENTS

    def title_rank(piece: dict[str, Any]) -> int:
        # titles without a Mass movement name (e.g. models) sort first
        return next(
            (i + 1 for i, m in enumerate(_MASS_MOVEMENTS) if m in piece["title"]), 0
        )

    def anchor_low(piece: dict[str, Any]) -> float:
        rows = piece["rows"]
        anchor = [r for r in rows if r["voice"] == sort_voice] or rows
        return min(r["low_ps"] for r in anchor)

    if isinstance(piece_order, list):
        wanted = [str(item) for item in piece_order]
        by_name = {}
        for piece in pieces:
            by_name.setdefault(piece["title"], piece)
            by_name.setdefault(piece["filename"], piece)
        ordered: list[dict[str, Any]] = []
        unknown = []
        for name in wanted:
            piece = by_name.get(name)
            if piece is None:
                unknown.append(name)
            elif piece not in ordered:
                ordered.append(piece)
        rest = [piece for piece in pieces if piece not in ordered]
        if unknown:
            notes.append(
                "piece_order names not in the data (ignored): " + ", ".join(unknown)
            )
        if rest:
            notes.append(
                "Pieces not in piece_order, added at the end: "
                + ", ".join(piece["title"] for piece in rest)
            )
        return ordered + rest, "custom piece order"

    order = resolve_option(piece_order, PIECE_ORDER_OPTIONS, "piece_order")
    if order == "mass":
        pieces = sorted(pieces, key=lambda p: (title_rank(p), anchor_low(p)))
    elif order == "range":
        pieces = sorted(pieces, key=anchor_low)
    elif order == "alpha":
        pieces = sorted(pieces, key=lambda p: p["title"])
    return pieces, _PIECE_ORDER_SETTINGS[order]


def _build_voice_range_payload(
    filename: str | None,
    filenames: list[str] | None,
    top_n: int | None,
    final: str | None,
    voices: list[str] | None,
    piece_order: str | list[str],
    sort_voice: str,
) -> dict[str, Any]:
    from crim_intervals.sorting_lists import _RANGE_REFERENCE_BY_FINAL
    from music21 import pitch

    if top_n is not None and int(top_n) < 1:
        raise ValueError("top_n must be at least 1, or None for the full range")
    final = _normalise_final(final)
    sort_voice = str(sort_voice)
    wanted_voices = [str(v) for v in voices] if voices else None
    scores = load_scores(filename, filenames)

    notes: list[str] = []
    pieces: list[dict[str, Any]] = []
    finals_found: list[str] = []
    for score in scores:
        ranges = score.piece.voice_ranges(
            top_n=_ALL_PITCHES if top_n is None else int(top_n)
        )
        piece_final = (
            str(ranges["Final"].iloc[0])
            if len(ranges) and ranges["Final"].notna().any()
            else None
        )
        finals_found.append(piece_final or "unknown")
        if final is not None and piece_final != final:
            continue
        rows = []
        for _, row in ranges.iterrows():
            voice = str(row["Voice"])
            if wanted_voices and voice not in wanted_voices:
                continue
            low, high = str(row["LowestNote"]), str(row["HighestNote"])
            rows.append(
                {
                    "voice": voice,
                    "low": low,
                    "high": high,
                    "low_ps": _ps(low),
                    "high_ps": _ps(high),
                    "range": f"{low} to {high}",
                }
            )
        if not rows:
            notes.append(f"{score.filename}: no voices to show")
            continue
        pieces.append(
            {
                "title": score.title,
                "composer": score.composer,
                "filename": score.filename,
                "final": piece_final,
                "rows": rows,
            }
        )

    if not pieces:
        found = ", ".join(
            f"{s.filename} ({f})" for s, f in zip(scores, finals_found, strict=True)
        )
        if final is not None:
            raise ValueError(f"No pieces with final {final}. Finals found: {found}")
        raise ValueError("No voice ranges to plot in: " + found)

    pieces, order_setting = _order_pieces(pieces, piece_order, sort_voice, notes)
    for piece in pieces:
        piece["rows"].sort(key=lambda r: _voice_key(r["voice"]))

    # One colour per voice, voices in number order (as in CRIM).
    all_voices = sorted(
        {row["voice"] for piece in pieces for row in piece["rows"]}, key=_voice_key
    )
    colours = crim_colours()
    voice_colours = {v: colours[i % len(colours)] for i, v in enumerate(all_voices)}
    for piece in pieces:
        for row in piece["rows"]:
            row["color"] = voice_colours[row["voice"]]

    # Reference lines only when the pieces shown share one final.
    shown_finals = {piece["final"] for piece in pieces if piece["final"]}
    the_final = next(iter(shown_finals)) if len(shown_finals) == 1 else None
    reference_lines = [
        {"ps": _ps(point), "label": point}
        for point in _RANGE_REFERENCE_BY_FINAL.get(the_final, [])
    ]
    if len(shown_finals) > 1:
        notes.append(
            "The pieces have different finals ("
            + ", ".join(sorted(shown_finals))
            + "), so no reference lines are drawn. Filter by final to see them."
        )
    elif the_final and not reference_lines:
        notes.append(f"CRIM has no reference pitches for final {the_final}.")

    lowest = min(r["low_ps"] for p in pieces for r in p["rows"])
    highest = max(r["high_ps"] for p in pieces for r in p["rows"])
    for line in reference_lines:
        lowest, highest = min(lowest, line["ps"]), max(highest, line["ps"])
    lo, hi = int(lowest) - 2, int(highest) + 2
    ticks = [
        {"ps": float(p), "label": pitch.Pitch(ps=p).nameWithOctave}
        for p in range(lo, hi + 1)
        if pitch.Pitch(ps=p).accidental is None
    ]

    if the_final:
        title = f"Voice Ranges in Pieces with Final {the_final}"
    elif len(pieces) == 1:
        title = "Voice Ranges"
    else:
        title = "Voice Ranges (several finals)"
    if len(pieces) == 1:
        only = pieces[0]
        label = (
            f"{only['composer']}: {only['title']}"
            if only["composer"]
            else only["title"]
        )
        title = f"Voice Ranges in {label}"

    return {
        "chart": "range",
        "title": title,
        "settings": settings_line(
            [
                f"top {top_n} pitches by duration"
                if top_n is not None
                else "full range",
                f"final: {final}" if final is not None else None,
                f"voices: {', '.join(wanted_voices)}" if wanted_voices else None,
                order_setting if len(pieces) > 1 else None,
                f"{len(pieces)} pieces" if len(pieces) > 1 else None,
            ]
        ),
        "notes": notes,
        "filename": scores[0].filename,
        "filenames": [score.filename for score in scores],
        "score_count": len(scores),
        "top_n": top_n,
        "final": final,
        "piece_order": order_setting,
        "sort_voice": sort_voice,
        "x_label": "Note range",
        "x_min": float(lo),
        "x_max": float(hi),
        "ticks": ticks,
        "reference_final": the_final,
        "reference_lines": reference_lines,
        "voices": [
            {
                "voice": v,
                "label": f"V{v}" if v.isdigit() else v,
                "color": voice_colours[v],
            }
            for v in all_voices
        ],
        "pieces": pieces,
    }


def _text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for piece in payload["pieces"]:
        final = f" (final {piece['final']})" if piece["final"] else ""
        lines.append(f"{piece['title']}{final}:")
        for row in piece["rows"]:
            label = f"V{row['voice']}" if row["voice"].isdigit() else row["voice"]
            lines.append(f"- {label}: {row['range']}")
    if payload["reference_lines"]:
        lines.append(
            "Reference pitches: "
            + ", ".join(line["label"] for line in payload["reference_lines"])
        )
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)


def plot_voice_range_chart(
    filename: str | None = None,
    filenames: list[str] | None = None,
    top_n: int | None = 7,
    final: str | None = None,
    voices: list[str] | None = None,
    piece_order: str | list[str] = "mass",
    sort_voice: str = "2",
) -> ToolResult:
    """Plot weighted (modal) voice ranges for one or more MEI scores.

    Ranges come from CRIM Intervals' ``ImportedPiece.voice_ranges``, the
    measure CRIM uses to tell modal types apart. Each voice's range runs from
    the lowest to the highest of its ``top_n`` most prominent pitches, ranked
    by how much of the voice's time they take up, so brief excursions don't
    stretch it. Voices are numbered from the top staff ('1' = highest). As in
    CRIM's ``visualizations.voice_range_chart``, each piece and voice gets a
    horizontal bar, and when the pieces share one final, dotted reference
    lines mark the modally significant pitches for that final (from
    ``crim_intervals.sorting_lists._RANGE_REFERENCE_BY_FINAL``, e.g. D3 G3 D4
    G4 D5 G5 for a final on G or D). For each staff's absolute lowest and
    highest notes in one score, ``plot_voice_ranges`` is simpler.

    Args:
        filename: One MEI file.
        filenames: Several MEI files to compare on one chart.
        top_n: How many of each voice's most prominent pitches (by duration)
            set its range. Default 7, as in CRIM. Smaller values give a
            narrower core range. ``None`` uses every pitch, giving the full
            range.
        final: Show only pieces with this final, e.g. ``"G"``, ``"D"`` or
            ``"Bb"``. Filtering to one final also brings its reference lines.
        voices: Show only these voice numbers, e.g. ``["1", "2"]``.
        piece_order: How pieces are ordered, top to bottom:
            ``"mass"`` (default) puts models (titles without a Mass movement
            name) first, then Mass movements in liturgical order, each by the
            lowest note of ``sort_voice``; ``"range"`` orders only by that
            lowest note; ``"alpha"`` by title; ``"given"`` keeps the order the
            files were given in. A list of titles or filenames gives exactly
            that order, with any others added at the end.
        sort_voice: The voice whose lowest note orders pieces for ``"mass"``
            and ``"range"`` (default ``"2"``). Pieces without it use their
            lowest note overall.
    """
    payload = _build_voice_range_payload(
        filename=filename,
        filenames=filenames,
        top_n=top_n,
        final=final,
        voices=voices,
        piece_order=piece_order,
        sort_voice=sort_voice,
    )
    return ToolResult(
        content=[TextContent(type="text", text=_text_summary(payload))],
        structured_content=payload,
    )
