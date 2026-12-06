# Note Distribution

The `plot_note_distribution` tool draws a bar chart of the notes (pitch with octave) in each voice, from lowest to highest, for one or more pieces.

It follows "Bar Graphs of Notes in Each Voice" in CRIM Intervals' visualization guide (tutorial 17):

1. The notes come from `ImportedPiece.notes()`.
2. Voices are numbered from the top staff with `numberParts`, so `V1` is the highest.
3. Each pitch is counted per voice.
4. Pitches are ordered low to high with CRIM's `sorting_lists.sort_pitch_values`.

Colours are CRIM's shared palette. The MCP draws the chart in its bar viewer (`ui://charts/bar.html`).

For pitch classes without octave, as a radar, use [Weighted Note Distribution](weighted-note-distribution.md).

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files, combined into one corpus chart |
| `include_rests` | `bool` | No | Count `Rest` as a category (default `False`) |
| `weight_by_duration` | `bool` | No | Add up durations in quarter notes instead of counting notes (default `False`) |
| `combine_unisons` | `bool` | No | Treat repeated notes of the same pitch as one (CRIM's `notes(combineUnisons=True)`; default `False`) |
| `group_by` | `str` | No | One colour per `"voice"` (default), `"title"`, `"composer"`, or `"none"` |
| `layout` | `str` | No | `"stacked"` (default), `"grouped"` or `"facet"` |
| `percent` | `bool` | No | Show percentages instead of counts (default `False`) |
| `pitch_order` | `str` or `list[str]` | No | `"pitch"` (default), `"recta"`, or a list of pitches |

Provide either `filename`, `filenames`, or both.

### Counting or weighting

By default each note counts once, so a passage of quick notes looks as important as a long held note. With `weight_by_duration=True`, each pitch's bar is the time it sounds, in quarter notes. This is the same measure that CRIM's `note_weights` uses for pitch classes.

### Pitch order

- `pitch`: CRIM's `sorting_lists.pitch_order`, the full chromatic gamut from C2 to C6
- `recta`: CRIM's `sorting_lists.recta_order`, musica recta pitches only. Pitches outside it go at the end, and a note says which.
- **a list**, e.g. `["D4", "E4", "F4", "G4"]`: only those pitches, in that order

### Grouping, layout and percentages

These work as in [Interval Distribution](interval-distribution.md#grouping): `group_by="title"` with `layout="facet"` and `percent=True` compares pieces of different lengths. In a stacked chart, percentages are shares of the whole; in grouped and faceted charts, they are shares of each group's total.

## Return Value

- **Text content:** the title and settings, then each group's counts (or durations) per pitch
- **Structured content:** the bar viewer's payload (as for [Cadence Bar Chart](cadence-bar-chart.md#return-value)), plus `include_rests`, `weight_by_duration`, `combine_unisons` and `pitch_order`. With `weight_by_duration`, `counts` and `total` are in quarter notes.

## Usage

!!! example "Try asking:"
    "Show the notes in each voice of Bach_BWV_0772.mei as a bar chart, one chart per voice"

!!! example "Weighted by duration:"
    "Bar chart of the notes in Morley_1595_12_Flora_wilt_thou.mei, weighted by duration"

!!! example "Compare pieces:"
    "Compare the notes of the first four Morley canzonets, one chart per piece, as percentages"

## Related Tools

- [Weighted Note Distribution](weighted-note-distribution.md): pitch classes by duration, as a radar
- [Voice Range Chart](voice-range-chart.md): each voice's weighted range
- [get_notes](../intervals/notes.md): the note table behind this chart
