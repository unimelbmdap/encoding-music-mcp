"""Shared steps for the voice-based bar charts (intervals, notes).

These charts follow the same recipe from the CRIM Intervals tutorials: take a
per-voice table from CRIM, number the voices with ``numberParts``, count (or
weigh) the values per group, put the categories in a CRIM order, and draw
stacked, grouped or faceted bars in CRIM's colours.
"""

from __future__ import annotations

from typing import Any, Iterable

from ._crim_chart_common import LoadedScore, crim_colours

__all__ = [
    "GROUP_BY_OPTIONS",
    "LAYOUT_OPTIONS",
    "BarCounts",
    "bar_text_summary",
    "custom_order",
    "percent_setting",
    "voice_label",
]

GROUP_BY_OPTIONS = ("voice", "title", "composer", "none")
LAYOUT_OPTIONS = ("stacked", "grouped", "facet")


def voice_label(column: Any) -> str:
    """'1' -> 'V1'; harmonic pairs '2_1' -> 'V2–V1'; part names unchanged."""
    parts = str(column).split("_")
    if all(part.isdigit() for part in parts):
        return "–".join(f"V{part}" for part in parts)
    return str(column)


def _voice_sort_key(column: str) -> tuple[Any, ...]:
    parts = str(column).split("_")
    if all(part.isdigit() for part in parts):
        return (0, *(int(part) for part in parts))
    return (1, str(column))


class BarCounts:
    """Counts (or weights) per group and category, groups kept in order."""

    def __init__(self, group_by: str, all_label: str) -> None:
        self.group_by = group_by
        self.all_label = all_label
        self.counts: dict[str, dict[str, float]] = {}
        self.files: dict[str, list[str]] = {}
        self.voice_keys: dict[str, tuple[Any, ...]] = {}
        self.values_seen: list[str] = []

    def label_for(self, score: LoadedScore, column: Any) -> str:
        if self.group_by == "voice":
            label = voice_label(column)
            self.voice_keys.setdefault(label, _voice_sort_key(str(column)))
            return label
        if self.group_by == "title":
            return score.title
        if self.group_by == "composer":
            return score.composer or "Unknown composer"
        return self.all_label

    def add(
        self,
        score: LoadedScore,
        column: Any,
        values: Iterable[str],
        weights: Iterable[float] | None = None,
    ) -> None:
        values = list(values)
        if not values:
            return
        label = self.label_for(score, column)
        group = self.counts.setdefault(label, {})
        files = self.files.setdefault(label, [])
        if score.filename not in files:
            files.append(score.filename)
        weights = list(weights) if weights is not None else [1.0] * len(values)
        for value, weight in zip(values, weights, strict=True):
            group[value] = group.get(value, 0.0) + float(weight)
        self.values_seen.extend(values)

    def labels(self) -> list[str]:
        """Groups in order: voices by number (as in CRIM), others as found."""
        labels = list(self.counts)
        if self.group_by == "voice":
            labels.sort(key=lambda label: self.voice_keys[label])
        return labels

    def series(
        self, categories: list[str], percent: bool, layout: str
    ) -> tuple[list[dict[str, Any]], float, float]:
        """Series for the bar viewer, plus the y maximum and the grand total."""
        labels = self.labels()
        colours = crim_colours()
        grand_total = sum(
            sum(self.counts[label].get(c, 0.0) for c in categories) for label in labels
        )
        series: list[dict[str, Any]] = []
        for index, label in enumerate(labels):
            group = self.counts[label]
            amounts = [_tidy(group.get(category, 0.0)) for category in categories]
            total = _tidy(sum(amounts))
            if percent:
                # Stacked bars share one whole; grouped and faceted bars are
                # each a share of their own group.
                denominator = grand_total if layout == "stacked" else total
                values = [a / denominator if denominator else 0.0 for a in amounts]
            else:
                values = [float(a) for a in amounts]
            series.append(
                {
                    "id": label.lower().replace(" ", "-"),
                    "label": label,
                    "color": colours[index % len(colours)],
                    "values": values,
                    "counts": amounts,
                    "total": total,
                    "filenames": self.files[label],
                }
            )
        if layout == "stacked":
            value_max = max(
                (sum(s["values"][i] for s in series) for i in range(len(categories))),
                default=0.0,
            )
        else:
            value_max = max(
                (max(s["values"], default=0.0) for s in series), default=0.0
            )
        return series, value_max, _tidy(grand_total)


def _tidy(amount: float) -> int | float:
    """Whole numbers as ints (counts), others rounded (durations)."""
    return int(amount) if float(amount).is_integer() else round(float(amount), 4)


def custom_order(
    order: list[str], present: Iterable[str], noun: str, parameter: str
) -> tuple[list[str], list[str]]:
    """Use a custom list as the categories, with notes on what it leaves out."""
    categories = [str(value) for value in order]
    present = set(present)
    notes = []
    missing = [c for c in categories if c not in present]
    left_out = sorted(present - set(categories))
    if missing:
        notes.append("Not found in the music: " + ", ".join(missing))
    if left_out:
        notes.append(
            f"{len(left_out)} other {noun}{'s are' if len(left_out) != 1 else ' is'}"
            f" not in {parameter} and not shown: " + ", ".join(left_out)
        )
    return categories, notes


def percent_setting(percent: bool, layout: str, noun: str) -> str:
    if not percent:
        return f"number of {noun}"
    if layout == "stacked":
        return f"percent of all {noun}"
    return f"percent of each group's {noun}"


def bar_text_summary(payload: dict[str, Any]) -> str:
    lines = [f"{payload['title']} ({' · '.join(payload['settings'])})"]
    for entry in payload["series"]:
        parts = [
            f"{category} {count}"
            for category, count in zip(
                payload["categories"], entry["counts"], strict=True
            )
            if count
        ]
        lines.append(f"- {entry['label']} ({entry['total']}): " + ", ".join(parts))
    lines.extend(f"Note: {note}" for note in payload["notes"])
    return "\n".join(lines)
