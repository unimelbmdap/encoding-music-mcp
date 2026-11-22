# Cadence Radar

The `plot_cadence_radar` tool shows the tonal footprint of one or more pieces. Cadence tones are arranged around a circle, and each polygon shows what percentage of a piece's cadences fall on each tone.

It reproduces CRIM Intervals' `visualizations.cadence_radar`. The data comes from `ImportedPiece.cadences()`, and the tone orders and colours come from CRIM, so the numbers and colours match a CRIM notebook. The MCP draws the chart in its own radar viewer (`ui://charts/radar.html`), because CRIM's version is a Plotly figure that MCP clients cannot display.

Cadence detection is designed for Renaissance vocal polyphony. Among the built-in files, use the Morley canzonets.

## Prerequisites

The chart needs an MCP client that supports the MCP Apps extension. Other clients still receive a text summary listing the percentages.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files to compare on one chart |
| `tone_ordering` | `str` or `list[str]` | No | `"diatonic"` (default), `"fifths"`, `"thirds"` or `"chromatic"`, or a custom list in music21 spelling |
| `group_by` | `str` | No | One polygon per `"title"` (default), `"composer"` or `"final"` |
| `limit_to_active` | `bool` | No | When `True` (default), show only tones that have cadences |

Provide either `filename`, `filenames`, or both.

### Tone orders

These are CRIM's `sorting_lists.cadence_tone_orders`:

- **diatonic**: `C D E- E F F# G A B- B C# G# A- D-`
- **fifths**: `C G D A E B F# C# G# A- E- B- F`
- **thirds**: `C E G B- D F A C# E- B F#`
- **chromatic**: `C C# D- D E- E F F# G- G G# A- A B- B`

Any tone found in the music but missing from the chosen order is added at the end, so no cadences are dropped.

### Grouping

Cadences are counted within each group before percentages are taken:

- `title`: one polygon per piece
- `composer`: all pieces by a composer combined
- `final`: pieces that share a final combined, labelled `Final G`, `Final F` and so on

### Cadences without a tone

A cadence row without a tone cannot appear on the chart. There are two kinds:

- **Unclassified:** CRIM found a cadence but could not give it a type, so it has no tone either.
- **Evaded or abandoned:** the cadence has a type but never reaches a goal tone. In many pieces, evaded cadences do have a tone and are counted.

The result's `notes` say how many of each were left out.

## Return Value

- **Text content:** the title and settings, then each group's percentages and counts
- **Structured content:** the radar viewer's payload

```python
{
    "chart": "radar",
    "title": "Cadence Tones in Corpus",
    "settings": ["18 cadences", "tone order: Fifths", "2 pieces"],
    "notes": ["1 cadence has no cadence type (CRIM could not classify it) and is not shown"],
    "filenames": ["Morley_1595_12_Flora_wilt_thou.mei", "Morley_1595_01_Go_ye_my_canzonettes.mei"],
    "tone_ordering": "fifths",
    "group_by": "title",
    "categories": ["C", "G", "D", "F"],
    "radial_max": 0.5,
    "value_format": "percent",
    "count_label": "cadences",
    "series_label": "Pieces",
    "series": [
        {
            "label": "Flora wilt thou, RISM A/I: M 3701.  No. 12",
            "color": "#4477AA",
            "values": [0.0, 0.5, 0.5, 0.0],
            "counts": [0, 5, 5, 0],
            "total": 10,
            "filenames": ["Morley_1595_12_Flora_wilt_thou.mei"],
        },
        ...
    ],
}
```

## Usage

!!! example "Try asking:"
    "Plot a cadence radar for Morley_1595_12_Flora_wilt_thou.mei"

!!! example "Compare pieces, ordered by fifths:"
    "Compare the cadence tones of the first six Morley canzonets on one radar chart, with tones in circle-of-fifths order"

!!! example "Group by final:"
    "Show a cadence radar for all the Morley canzonets, grouped by final"

In the viewer, click a legend entry to hide or show that polygon, and hover over a point to see its percentage and count.

## Related Tools

- [get_cadences](../intervals/cadences.md): the cadence table behind this chart
- [Cadence Bar Chart](cadence-bar-chart.md): the same cadences as bars, by type or by tone
- [Weighted Note Distribution](weighted-note-distribution.md): a radar of pitch classes by duration
