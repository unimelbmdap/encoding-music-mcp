# Cadence Progress

The `plot_cadence_progress` tool shows where each cadence falls in a piece. The x axis is progress through the piece (0% = start, 100% = end), the y axis is the cadence tone, and each dot is coloured by cadence type. With several pieces, each gets its own row, since progress is measured within each piece.

It reproduces CRIM Intervals' `visualizations.cadence_progress`. The data comes from `ImportedPiece.cadences()`, and the tone order and type colours come from CRIM, so the chart matches a CRIM notebook. The MCP draws the chart in its own progress viewer (`ui://charts/progress.html`), because CRIM's version is a Plotly figure that MCP clients cannot display.

Cadence detection is designed for Renaissance vocal polyphony. Among the built-in files, use the Morley canzonets.

## Prerequisites

The chart needs an MCP client that supports the MCP Apps extension. Other clients still receive a text summary listing each cadence's position, measure, beat, type and tone.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files, one row per piece |
| `tone_ordering` | `str` or `list[str]` | No | Order of tones from the bottom of the y axis up: `"flats_to_sharps"` (default), `"diatonic"`, `"fifths"`, `"thirds"` or `"chromatic"`, or a custom list in music21 spelling |

Provide either `filename`, `filenames`, or both.

### Tone order

The default, `"flats_to_sharps"`, is CRIM's `sorting_lists.cadence_progress_tone_order`:

`E- B- F C G D A E B F#` (bottom to top)

Flat-side tones sit low and sharp-side tones high, so a move to the sharp side shows as a rise. The other names use CRIM's `sorting_lists.cadence_tone_orders` (listed on the [Cadence Radar](cadence-radar.md#tone-orders) page). Only tones that have cadences are shown, and any tone missing from the order is added at the top.

### Colours

Each cadence type takes its colour from CRIM's `sorting_lists.cadence_type_colors`. Each family has one colour, with evaded and abandoned forms in lighter tints of it. The legend lists types in CRIM's `cadence_type_order`, with the number of cadences of each.

### Cadences without a tone

A cadence with no tone has no row to sit in, so it is left out. The result's `notes` say how many, and whether they were unclassified or evaded or abandoned (see [Cadence Radar](cadence-radar.md#cadences-without-a-tone)).

## Return Value

- **Text content:** the title and settings, then each cadence in order: position, measure and beat, type and tone
- **Structured content:** the progress viewer's payload

```python
{
    "chart": "progress",
    "title": "Progress of Cadences in Morley, Thomas: Flora wilt thou, RISM A/I: M 3701.  No. 12",
    "settings": ["10 cadences"],
    "notes": ["1 cadence has no cadence type (CRIM could not classify it) and is not shown"],
    "filenames": ["Morley_1595_12_Flora_wilt_thou.mei"],
    "tone_ordering": "flats_to_sharps",
    "x_label": "Progress through the piece",
    "y_label": "Tone",
    "categories": ["G", "D"],          # bottom to top
    "group_label": "Cadence Type",
    "groups": [
        {"label": "Authentic", "color": "#4477AA", "count": 5},
        ...
    ],
    "marker_size": "large",
    "panels": [
        {
            "id": "Morley_1595_12_Flora_wilt_thou.mei",
            "label": None,             # the piece title when there are several pieces
            "filename": "Morley_1595_12_Flora_wilt_thou.mei",
            "points": [
                {
                    "x": 0.396,
                    "y": "D",
                    "group": "Authentic",
                    "measure": 21.0,
                    "beat": 1.0,
                    "tooltip": "Authentic on D\nm. 21, beat 1",
                },
                ...
            ],
        }
    ],
}
```

## Usage

!!! example "Try asking:"
    "Show where the cadences fall in Morley_1595_12_Flora_wilt_thou.mei"

!!! example "Compare pieces:"
    "Plot the cadence progress of the first six Morley canzonets, one row per piece"

!!! example "A different tone order:"
    "Cadence progress for the Morley canzonets with tones in diatonic order"

In the viewer, click a cadence type in the legend to hide or show it, and hover over a dot to see the measure and beat.

## Related Tools

- [get_cadences](../intervals/cadences.md): the cadence table behind this chart
- [Cadence Bar Chart](cadence-bar-chart.md): cadence types or tones counted as bars
- [Cadence Radar](cadence-radar.md): the share of cadences on each tone
