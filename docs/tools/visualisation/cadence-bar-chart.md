# Cadence Bar Chart

The `plot_cadence_bar_chart` tool counts the cadences in one or more pieces, either by cadence type (Authentic, Clausula Vera, Evaded Clausula Vera and so on) or by cadence tone. There is one bar per piece, composer or final in each category, so pieces can be compared side by side.

It reproduces CRIM Intervals' `visualizations.cadence_bar_chart`. The data comes from `ImportedPiece.cadences()`, and the orders and colours come from CRIM, so the numbers and colours match a CRIM notebook. The MCP draws the chart in its own bar viewer (`ui://charts/bar.html`), because CRIM's version is a Plotly figure that MCP clients cannot display.

Cadence detection is designed for Renaissance vocal polyphony. Among the built-in files, use the Morley canzonets.

## Prerequisites

The chart needs an MCP client that supports the MCP Apps extension. Other clients still receive a text summary listing the percentages or counts.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files to compare on one chart |
| `by` | `str` | No | `"type"` (default) for cadence types, or `"tone"` for cadence tones |
| `percent` | `bool` | No | `True` (default) shows each bar as a percentage of its group's cadences; `False` shows the number of cadences |
| `group_by` | `str` | No | One bar colour per `"title"` (default), `"composer"` or `"final"` |
| `tone_ordering` | `str` or `list[str]` | No | Order of tones when `by="tone"`: `"diatonic"` (default), `"fifths"`, `"thirds"` or `"chromatic"`, or a custom list in music21 spelling |

Provide either `filename`, `filenames`, or both.

### Order of the bars

- **Cadence types** follow CRIM's `sorting_lists.cadence_type_order`, which keeps each family together: Authentic, Evaded Authentic, Abandoned Authentic, then Clausula Vera and its evaded and abandoned forms, and so on.
- **Cadence tones** follow one of CRIM's `sorting_lists.cadence_tone_orders` (listed on the [Cadence Radar](cadence-radar.md#tone-orders) page).

Only categories that have cadences are shown. Any type or tone missing from the chosen order is added at the end.

### Percent or count

Percentages are taken within each group, so a short piece and a long one can be compared. Use `percent=False` to see how many cadences each piece actually has.

### Grouping and colours

- `title`: one bar colour per piece
- `composer`: all pieces by a composer combined
- `final`: pieces that share a final combined, labelled `Final G`, `Final F` and so on

Groups take CRIM's palette (`visualizations.contrasting_colors`) in order. When the chart has a single group and shows cadence types, each bar is instead coloured by its type, using CRIM's `sorting_lists.cadence_type_colors`. Each family has one colour, with evaded and abandoned forms in lighter tints of it.

### Cadences left out

- A cadence CRIM could not classify has no type. It is left out of both charts, as in CRIM.
- An evaded or abandoned cadence that never reaches a goal tone has no tone. It is counted by type, but left out of the tone chart.

The result's `notes` say how many cadences were left out and why.

## Return Value

- **Text content:** the title and settings, then each group's percentages (or counts)
- **Structured content:** the bar viewer's payload

```python
{
    "chart": "bar",
    "title": "Cadence Types by Title",
    "settings": ["percent of each group's cadences", "18 cadences", "2 pieces"],
    "notes": ["1 cadence has no cadence type (CRIM could not classify it) and is not shown"],
    "filenames": ["Morley_1595_12_Flora_wilt_thou.mei", "Morley_1595_01_Go_ye_my_canzonettes.mei"],
    "by": "type",
    "percent": True,
    "group_by": "title",
    "tone_ordering": "diatonic",
    "layout": "grouped",
    "categories": ["Authentic", "Evaded Authentic", "Clausula Vera", "Evaded Clausula Vera"],
    "x_label": "Cadence Type",
    "y_label": "Percent of cadences",
    "value_format": "percent",
    "value_max": 0.5,
    "count_label": "cadences",
    "series_label": "Pieces",
    "color_by": "series",
    "category_colors": {},
    "series": [
        {
            "label": "Flora wilt thou, RISM A/I: M 3701.  No. 12",
            "color": "#4477AA",
            "values": [0.5, 0.0, 0.1, 0.4],
            "counts": [5, 0, 1, 4],
            "total": 10,
            "filenames": ["Morley_1595_12_Flora_wilt_thou.mei"],
        },
        ...
    ],
}
```

Percent values are fractions (`0.5` is 50%). With `percent=False`, `values` repeats `counts`.

## Usage

!!! example "Try asking:"
    "Show the cadence types in Morley_1595_12_Flora_wilt_thou.mei as a bar chart"

!!! example "Compare tones across pieces:"
    "Compare the cadence tones of the first six Morley canzonets in a bar chart, in circle-of-fifths order"

!!! example "Raw counts, grouped by final:"
    "Bar chart of cadence types for all the Morley canzonets, grouped by final, as counts rather than percentages"

In the viewer, click a legend entry to hide or show that group's bars, and hover over a bar to see its percentage and count.

## Related Tools

- [get_cadences](../intervals/cadences.md): the cadence table behind this chart
- [Cadence Radar](cadence-radar.md): the share of cadences on each tone, as a radar
