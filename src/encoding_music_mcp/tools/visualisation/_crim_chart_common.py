"""Shared helpers for chart tools modelled on CRIM Intervals' visualizations.

Each chart tool gets its data from a CRIM method, prepares it the way the
matching ``crim_intervals.visualizations`` function does, and returns a JSON
payload for one of the generic ``ui://charts/*`` viewers. These helpers hold
the parts every such tool shares: loading scores, CRIM's ordering rule, CRIM's
colours and the settings line shown under a chart title.

CRIM is imported inside functions so the MCP server starts without loading it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from ..helpers import get_mei_filepath
from ..intervals import _load_crim_score
from ..metadata import get_mei_metadata
from .melodic_ngram_heatmap import _resolve_filenames, _score_label

__all__ = [
    "LoadedScore",
    "chart_title_label",
    "crim_colours",
    "load_scores",
    "ordered_with_extras",
    "resolve_named_order",
    "resolve_option",
    "settings_line",
]


@dataclass
class LoadedScore:
    """One score loaded through CRIM, with the labels charts use for it."""

    filename: str
    piece: Any
    title: str
    composer: str | None


def load_scores(
    filename: str | None,
    filenames: list[str] | None,
) -> list[LoadedScore]:
    """Load each requested file once through CRIM (which caches parsed pieces).

    Titles are made unique, so two files that share a title never merge into
    one group when charts group by title.
    """
    scores: list[LoadedScore] = []
    for score_filename in _resolve_filenames(filename, filenames):
        filepath = get_mei_filepath(score_filename)
        if not filepath.exists():
            raise FileNotFoundError(f"MEI file not found: {score_filename}")
        metadata = get_mei_metadata(score_filename)
        title = _score_label(score_filename, metadata)
        if any(score.title == title for score in scores):
            title = f"{title} ({score_filename})"
        scores.append(
            LoadedScore(
                filename=score_filename,
                piece=_load_crim_score(filepath),
                title=title,
                composer=metadata.get("composer"),
            )
        )
    return scores


def ordered_with_extras(order: Iterable[str], values: Iterable[Any]) -> list[str]:
    """CRIM's ordering rule: ``order``, then any other values found, sorted.

    Mirrors ``crim_intervals.visualizations._ordered_with_extras`` so a custom
    order never silently drops data.
    """
    order = [str(item) for item in order]
    seen = {str(value) for value in values if value is not None and value == value}
    extras = sorted(value for value in seen if value not in order)
    return order + extras


def resolve_named_order(
    value: str | list[str],
    orders: dict[str, list[str]],
    parameter: str,
) -> tuple[str, list[str]]:
    """Resolve a named CRIM order (case-insensitive) or accept a custom list.

    Returns the CRIM name of the order (e.g. ``"Fifths"``), or ``"custom"``,
    together with the ordered values.
    """
    if isinstance(value, list):
        if not value:
            raise ValueError(f"{parameter} list must not be empty")
        return "custom", [str(item) for item in value]
    lookup = {name.lower(): name for name in orders}
    name = lookup.get(str(value).strip().lower())
    if name is None:
        options = ", ".join(f"'{key.lower()}'" for key in orders)
        raise ValueError(f"{parameter} must be one of {options}, or a list")
    return name, list(orders[name])


def resolve_option(value: str, options: Iterable[str], parameter: str) -> str:
    """Validate a lower-case option string."""
    options = tuple(options)
    resolved = str(value).strip().lower()
    if resolved not in options:
        allowed = ", ".join(f"'{option}'" for option in options)
        raise ValueError(f"{parameter} must be one of {allowed}")
    return resolved


def crim_colours() -> list[str]:
    """CRIM's shared chart palette (``visualizations.contrasting_colors``).

    Groups are coloured in order of first appearance, as in CRIM's charts, so
    a piece gets the same colour here as in a CRIM notebook.
    """
    from crim_intervals.visualizations import contrasting_colors

    return list(contrasting_colors)


def chart_title_label(scores: list[LoadedScore]) -> str:
    """'Composer: Title' for one piece, 'Corpus' for several (as in CRIM)."""
    if len(scores) > 1:
        return "Corpus"
    score = scores[0]
    return f"{score.composer}: {score.title}" if score.composer else score.title


def settings_line(parts: Iterable[str | None]) -> list[str]:
    """The phrases CRIM prints under a chart title, with blanks removed."""
    return [part for part in parts if part]
