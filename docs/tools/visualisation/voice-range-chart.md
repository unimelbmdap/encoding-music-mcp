# Voice Range Chart

The `plot_voice_range_chart` tool shows the weighted (modal) range of each voice, for one or more pieces. Each voice is a horizontal bar on a pitch axis. When the pieces share one final, dotted reference lines mark the modally significant pitches for that final.

It reproduces CRIM Intervals' `visualizations.voice_range_chart`. The ranges come from `ImportedPiece.voice_ranges()`, which CRIM uses to tell modal types apart. The MCP draws the chart in its own range viewer (`ui://charts/range.html`), because CRIM's version is a Plotly figure that MCP clients cannot display.

For each staff's absolute lowest and highest notes in a single score, [`plot_voice_ranges`](voice-ranges.md) is simpler.

## Weighted ranges

A voice's absolute range can be stretched by one brief excursion. CRIM's weighted range ignores those:

1. It adds up how much of the voice's time each pitch takes.
2. It keeps the `top_n` pitches that take the most time (7 by default).
3. The range runs from the lowest to the highest of those pitches.

Use `top_n` to choose how strict this is. A smaller number gives a narrower core range. `top_n=None` keeps every pitch, giving the absolute range, so the two measures can be compared.

Voices are numbered from the top staff down (`V1` is the highest), so voices can be compared across pieces.

## Prerequisites

The chart needs an MCP client that supports the MCP Apps extension. Other clients still receive a text summary of each voice's range.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files to compare on one chart |
| `top_n` | `int` or `None` | No | How many of each voice's most prominent pitches set its range (default `7`); `None` gives the full range |
| `final` | `str` | No | Show only pieces with this final, e.g. `"G"`, `"D"` or `"Bb"` |
| `voices` | `list[str]` | No | Show only these voice numbers, e.g. `["1", "2"]` |
| `piece_order` | `str` or `list[str]` | No | `"mass"` (default), `"range"`, `"alpha"`, `"given"`, or a list of titles or filenames |
| `sort_voice` | `str` | No | The voice whose lowest note orders pieces for `"mass"` and `"range"` (default `"2"`) |

Provide either `filename`, `filenames`, or both.

### Piece order

Pieces are listed top to bottom. Voices within a piece always run from V1 down.

- `mass`: models (titles without a Mass movement name) first, then Mass movements in liturgical order (Kyrie, Gloria, Credo, Sanctus, Agnus Dei). Within each group, pieces are ordered by the lowest note of `sort_voice`. For pieces that aren't Mass movements, this is the same as `range`.
- `range`: by the lowest note of `sort_voice` only
- `alpha`: alphabetically by title
- `given`: the order the files were given in
- **a list**: exactly that order, by title or filename. Any other pieces are added at the end, and the result's `notes` say which.

### Reference lines

When every piece shown has the same final, the chart draws CRIM's reference pitches for that final (`sorting_lists._RANGE_REFERENCE_BY_FINAL`):

| Final | Reference pitches |
|-------|-------------------|
| D, G | D3 G3 D4 G4 D5 G5 |
| E | E3 C3 E4 C4 E5 C5 |
| F | C3 F3 C4 F4 C5 F5 |
| A | E3 A3 E4 A4 E5 A5 |
| C | C3 G3 C4 G4 C5 G5 |

If the pieces have different finals, no lines are drawn and a note suggests filtering with `final`.

## Return Value

- **Text content:** the title and settings, then each piece's final and each voice's range
- **Structured content:** the range viewer's payload

```python
{
    "chart": "range",
    "title": "Voice Ranges in Pieces with Final G",
    "settings": ["top 7 pitches by duration", "final: G", "models, then Mass movements", "4 pieces"],
    "notes": [],
    "top_n": 7,
    "final": "G",
    "piece_order": "models, then Mass movements",
    "sort_voice": "2",
    "x_label": "Note range",
    "x_min": 48.0,                     # music21 pitch space (60 = C4)
    "x_max": 81.0,
    "ticks": [{"ps": 48.0, "label": "C3"}, ...],
    "reference_final": "G",
    "reference_lines": [{"ps": 50.0, "label": "D3"}, ...],
    "voices": [{"voice": "1", "label": "V1", "color": "#4477AA"}, ...],
    "pieces": [
        {
            "title": "Flora wilt thou, RISM A/I: M 3701.  No. 12",
            "composer": "Morley, Thomas",
            "filename": "Morley_1595_12_Flora_wilt_thou.mei",
            "final": "G",
            "rows": [
                {"voice": "1", "low": "G4", "high": "E5", "low_ps": 67.0, "high_ps": 76.0,
                 "range": "G4 to E5", "color": "#4477AA"},
                ...
            ],
        },
        ...
    ],
}
```

## Usage

!!! example "Try asking:"
    "Show the voice ranges of the Morley canzonets with final G"

!!! example "A stricter core range:"
    "Plot the voice ranges of all the Morley canzonets using the top 4 pitches by duration"

!!! example "Weighted against full range:"
    "Compare the weighted and full voice ranges of Morley_1595_12_Flora_wilt_thou.mei"

In the viewer, click a voice in the legend to hide or show it, and hover over a bar to see its range in semitones.

## Related Tools

- [Voice Ranges](voice-ranges.md): absolute lowest and highest notes per staff, for one score
- [Weighted Note Distribution](weighted-note-distribution.md): how much time each pitch class takes
