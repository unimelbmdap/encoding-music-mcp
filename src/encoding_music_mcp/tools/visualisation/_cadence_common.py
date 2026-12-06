"""Cadence helpers shared by the CRIM cadence chart tools.

All cadence charts start from ``ImportedPiece.cadences()``. Some of its rows
can't be drawn on every chart:

- a row with no ``CadType`` is a cadence CRIM could not classify (it usually
  has no ``Tone`` either);
- a row with a type but no ``Tone`` is an evaded or abandoned cadence that
  never reaches a goal tone.

The helpers here load the table, label each piece for grouping, and write the
notes that say how many rows a chart leaves out and why.
"""

from __future__ import annotations

from typing import Any

from ._crim_chart_common import LoadedScore

__all__ = [
    "GROUP_BY_OPTIONS",
    "GROUP_LABELS",
    "cadence_exclusion_notes",
    "group_label",
    "piece_cadences",
]

# Groupings: CRIM's `groupby_column` choices ('Title', 'Composer'), plus the
# piece's final from `cadences(include_final=True)`.
GROUP_BY_OPTIONS = ("title", "composer", "final")
GROUP_LABELS = {"title": "Pieces", "composer": "Composers", "final": "Finals"}


def piece_cadences(score: LoadedScore, include_final: bool = False) -> Any:
    """Return CRIM's cadence table for one piece, or raise a readable error."""
    try:
        return score.piece.cadences(include_final=include_final)
    except (ValueError, KeyError) as error:
        raise ValueError(
            f"Cadence detection is not supported for {score.filename}. "
            "It is designed for Renaissance vocal polyphony. "
            f"CRIM reported: {error}"
        ) from error


def group_label(score: LoadedScore, group_by: str, cadences: Any) -> str:
    """The group a piece's cadences belong to: its title, composer or final."""
    if group_by == "composer":
        return score.composer or "Unknown composer"
    if group_by == "final":
        from crim_intervals.sorting_lists import extract_letter

        # cadences() reports the final with its octave (e.g. 'G4'); CRIM's
        # charts group finals by pitch class, so drop the octave.
        finals = cadences["Final"].dropna() if "Final" in cadences.columns else []
        final = (
            extract_letter(finals.iloc[0], include_rests=False) if len(finals) else None
        )
        return f"Final {final}" if final else "Final unknown"
    return score.title


def _cadence_phrase(count: int) -> str:
    return f"{count} cadence{' has' if count == 1 else 's have'}"


def _shown_phrase(count: int) -> str:
    return f"{'is' if count == 1 else 'are'} not shown"


def cadence_exclusion_notes(
    cadences: Any, require_type: bool, require_tone: bool
) -> list[str]:
    """Notes saying how many cadence rows a chart leaves out, and why.

    ``require_type`` drops rows with no ``CadType``; ``require_tone`` drops
    rows with no ``Tone``. Rows with neither are reported once, as
    unclassified.
    """
    no_type = cadences["CadType"].isna()
    no_tone = cadences["Tone"].isna()
    excluded = (no_type if require_type else False) | (
        no_tone if require_tone else False
    )
    unclassified = int((excluded & no_type).sum())
    untoned = int((excluded & ~no_type).sum())
    notes = []
    if unclassified:
        notes.append(
            f"{_cadence_phrase(unclassified)} no cadence type (CRIM could not "
            f"classify {'it' if unclassified == 1 else 'them'}) and "
            f"{_shown_phrase(unclassified)}"
        )
    if untoned:
        notes.append(
            f"{_cadence_phrase(untoned)} no tone (evaded or abandoned) and "
            f"{_shown_phrase(untoned)}"
        )
    return notes
