# Weighted Note Distribution

The `plot_weighted_note_distribution` tool displays a radar chart of pitch-class usage for one or more MEI scores, weighted by note duration.

For example:


![alt text](../../../images/note_radar.png)


## Overview

The weights come from CRIM Intervals' `ImportedPiece.note_weights`, the same function used in CRIM notebooks, so the MCP and the notebooks give the same numbers. Each pitch class is weighted by its total duration in quarter notes, summed across voices, so longer notes count for more than short passing notes.

The pitch-class orders come from `crim_intervals.sorting_lists.note_pitch_class_orders`. The MCP draws the chart itself in an SVG viewer, because CRIM's `radar_note_plot` returns a Plotly figure that MCP clients cannot display.

By default the chart:

- draws one polygon per score
- orders pitch classes by the circle of fifths
- leaves out rests and scales each pitch class as a share of sounding time
- hides pitch classes that never occur

## Prerequisites

This tool requires an MCP client that supports the MCP Apps extension. Without the extension, the tool still returns a short text description.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | Name of one MEI file |
| `filenames` | `list[str]` | Conditionally | Two or more MEI files to overlay on one figure |
| `pitch_class_order` | `str` or `list[str]` | No | `"fifths"` (default), `"chromatic"` or `"diatonic"` from CRIM's `sorting_lists`, or a custom list in music21 spelling |
| `group_by` | `str` | No | One polygon per `"title"` (default), `"composer"`, `"final"` or `"staff"` |
| `group_by_staff` | `bool` | No | Older shortcut for `group_by="staff"` |
| `include_rests` | `bool` | No | When `True`, add a `Rest` spoke and scale over total time |
| `limit_to_active` | `bool` | No | When `True` (default), omit pitch classes with zero weight |

Provide either `filename`, `filenames`, or both.

### Pitch-class orders

The orders are CRIM's own lists, in music21 spelling (`-` for flat):

- **fifths**: `C G D A E B F# C# G# D# A# E# B# F## D- A- E- B- F G- F-`
- **chromatic**: `C C# D- D D# E- E F- E# F F# G- F## G G# A- A A# B- B B#`
- **diatonic**: naturals first, then flats, then sharps

Because spellings are kept, C# and D- are separate spokes. Any pitch class that appears in the music but is missing from the chosen order is added at the end. When `limit_to_active` is `False`, every spoke in the order is shown, which means 21 spokes for the named orders.

### Grouping

Durations are summed within each group before scaling, as in CRIM's `radar_note_plot`:

- `title`: each score is its own polygon (two files with the same title stay separate)
- `composer`: all scores by one composer are combined into one polygon
- `final`: scores that share a final are combined, labelled `Final G`, `Final D` and so on
- `staff`: one polygon per voice of each score

## Return Value

The tool returns a `ToolResult` with:

- **Text content**: A short description of the rendered chart
- **Structured content**: Score metadata, ordered pitch-class labels, and one or more weighted traces for the viewer app

```python
{
    "filename": "Bach_BWV_0772.mei",
    "filenames": ["Bach_BWV_0772.mei"],
    "score_count": 1,
    "scores": [
        {"filename": "Bach_BWV_0772.mei", "title": "...", "composer": "..."},
    ],
    "title": "Invention No. 1 in C major,  BWV 772",
    "composer": "Bach, Johann Sebastian",
    "pitch_class_order": "fifths",
    "group_by": "title",
    "group_by_staff": False,
    "include_rests": False,
    "limit_to_active": True,
    "categories": ["C", "G", "D", "A", "E", "B", "F#", "C#", "G#", "B-", "F"],
    "radial_max": 0.16,
    "traces": [
        {
            "label": "Invention No. 1 in C major,  BWV 772",
            "color": "#d9485f",
            "values": [0.156, 0.139, 0.151, ...],
            "raw_weights_quarter_length": [25.625, 22.75, 24.75, ...],
            "total_weight_quarter_length": 163.75,
            "note_count": 456,
            "filenames": ["Bach_BWV_0772.mei"],
        }
    ],
}
```

## Usage

!!! example "Try asking:"
    "Plot the weighted note distribution for Bach_BWV_0772.mei"

!!! example "Overlay multiple scores:"
    "Plot the weighted note distribution for Bach_BWV_0772.mei and Bach_BWV_0773.mei on one chart"

!!! example "Or per staff:"
    "Plot the weighted note distribution for Bach_BWV_0772.mei by staff"

!!! example "Or by final, across a set of pieces:"
    "Compare the weighted note distributions of these Morley canzonets grouped by final"

## How It Works

1. Each score is loaded once with CRIM Intervals (no separate reading of the MEI)
2. `ImportedPiece.note_weights` sums each pitch class's duration in quarter notes; the `staff` grouping uses CRIM's `notes()` and `durations()` tables for each voice
3. Durations are summed within each group and scaled to proportions
4. The pitch classes are arranged in the requested CRIM order
5. The viewer renders those values as one or more radar polygons

Inherited from CRIM:

- accidentals carried through a measure are applied
- tied notes are merged into one note
- in a chord, only the top note is counted (see [Future development ideas](../../development/future-ideas.md))

## Use Cases

- See which pitch classes dominate a single piece
- Compare two or more pieces as translucent polygons on the same radar chart
- Compare groups of pieces by composer or by final
- Compare tonal emphasis across voices in a polyphonic score

## Related Tools

- [get_notes](../intervals/notes.md) - Extract unweighted note-event tables
- [plot_voice_ranges](voice-ranges.md) - Compare staff pitch spans instead of pitch-class emphasis
