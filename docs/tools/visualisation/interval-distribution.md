# Interval Distribution

The `plot_interval_distribution` tool draws a bar chart of the melodic intervals in each voice, or the harmonic intervals between each pair of voices, for one or more pieces.

It follows the interval charts in CRIM Intervals' tutorials: [06 Melodic Intervals](https://github.com/HCDigitalScholarship/intervals/blob/main/tutorial/06_Melodic_Intervals.md) and [07 Harmonic Intervals](https://github.com/HCDigitalScholarship/intervals/blob/main/tutorial/07_Harmonic_Intervals_Sonorities.md):

1. The intervals come from `ImportedPiece.melodic()` or `ImportedPiece.harmonic()`.
2. Voices are numbered from the top staff with `numberParts`: `V1` is the highest, and harmonic voice pairs are shown as `V2–V1`.
3. Intervals are counted per voice (or voice pair).
4. The x axis is ordered with CRIM's `sorting_lists.sort_interval_values`. It runs from the largest descending interval (for harmonic intervals, the widest voice crossing), through the unison, to the largest ascending one.

Colours are CRIM's shared palette, so a voice has the same colour here as in the other charts. The MCP draws the chart in its own bar viewer (`ui://charts/bar.html`).

For the interval tables themselves, use [`get_melodic_intervals`](../intervals/melodic.md) and [`get_harmonic_intervals`](../intervals/harmonic.md).

## Prerequisites

The chart needs an MCP client that supports the MCP Apps extension. Other clients still receive a text summary of the counts for each voice.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files, combined into one corpus chart |
| `interval_type` | `str` | No | `"melodic"` (default) or `"harmonic"` |
| `kind` | `str` | No | `"q"` (default, with quality: m3, P5), `"d"` (diatonic: 3, 5), `"c"` (chromatic, in semitones) or `"z"` (zero-based diatonic) |
| `compound` | `bool` | No | `True` (default) keeps compound intervals such as 10ths; `False` reduces them to within an octave |
| `directed` | `bool` | No | `True` (default) keeps direction; `False` ignores it |
| `include_rests` | `bool` | No | Count `Rest` as a category (default `False`) |
| `group_by` | `str` | No | One colour per `"voice"` (default), `"title"`, `"composer"`, or `"none"` |
| `layout` | `str` | No | `"stacked"` (default), `"grouped"` or `"facet"` |
| `percent` | `bool` | No | Show percentages instead of counts (default `False`) |
| `interval_order` | `list[str]` | No | Show only these intervals, in this order |

Provide either `filename`, `filenames`, or both.

### Grouping

- `voice`: one colour per voice, or per voice pair for harmonic intervals. With several pieces, voices with the same number are combined, as in the tutorials' corpus charts.
- `title`: one colour per piece, to compare pieces
- `composer`: one colour per composer
- `none`: every voice counted together

### Layout

- `stacked`: one bar per interval, stacked by group (the tutorials' combined chart)
- `grouped`: the groups' bars side by side
- `facet`: a small chart for each group, all on the same scale (the tutorials' per-voice charts)

### Percentages

With `percent=True`:

- **Stacked:** each segment is a share of all the intervals shown, so a whole bar shows that interval's share overall.
- **Grouped and facet:** each bar is a share of its own group's intervals. Use this to compare pieces of different lengths, for example `group_by="title", layout="facet", percent=True`.

### Choosing intervals

`interval_order` shows only the intervals you list, in your order, for example steps only: `["-M2", "-m2", "m2", "M2"]`. The result's `notes` list any intervals that were left out, and any listed ones not found in the music.

## Return Value

- **Text content:** the title and settings, then each group's interval counts
- **Structured content:** the bar viewer's payload (the same shape as [Cadence Bar Chart](cadence-bar-chart.md#return-value), with the interval settings added)

```python
{
    "chart": "bar",
    "title": "Distribution of Melodic Intervals in Morley, Thomas: Flora wilt thou, RISM A/I: M 3701.  No. 12",
    "settings": ["melodic: with quality, directed, compound", "number of intervals", "264 intervals"],
    "notes": [],
    "interval_type": "melodic",
    "kind": "q",
    "compound": True,
    "directed": True,
    "include_rests": False,
    "percent": False,
    "group_by": "voice",
    "layout": "stacked",
    "categories": ["-P8", "-M6", "-P5", "-P4", "-M3", "-m3", "-M2", "-m2", "P1", "m2", "M2", ...],
    "x_label": "Interval",
    "y_label": "Number of intervals",
    "value_format": "count",
    "series_label": "Voices",
    "series": [
        {"label": "V1", "color": "#4477AA", "values": [...], "counts": [...], "total": 132, ...},
        {"label": "V2", "color": "#CC6677", ...},
    ],
    ...
}
```

## Usage

!!! example "Try asking:"
    "Show the melodic intervals in Morley_1595_12_Flora_wilt_thou.mei as a bar chart"

!!! example "One chart per voice:"
    "Plot the melodic intervals of each voice in Bach_BWV_0772.mei separately, as diatonic intervals"

!!! example "Harmonic intervals, simple:"
    "Bar chart of the harmonic intervals in Bach_BWV_0772.mei, reduced to within an octave"

!!! example "Compare pieces:"
    "Compare the melodic intervals of the first four Morley canzonets, one chart per piece, as percentages"

In the viewer, click a legend entry to hide or show a group, and hover over a bar to see its count.

## Related Tools

- [get_melodic_intervals](../intervals/melodic.md) and [get_harmonic_intervals](../intervals/harmonic.md): the interval tables behind this chart
- [Cadence Bar Chart](cadence-bar-chart.md): the same bar viewer, for cadences
