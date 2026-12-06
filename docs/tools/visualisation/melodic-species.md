# Melodic Species

The `plot_melodic_species` tool shows which octave species the melodic leaps of a piece articulate, and where in the piece they fall.

It reproduces CRIM Intervals' `visualizations.plot_species`. The data comes from `ImportedPiece.melodic_species()`:

1. It finds leaps of a fourth, fifth or octave.
2. It labels each one with its starting note, for example `C_5` (C up a fifth).
3. It maps each label to the fourth or fifth it outlines (`C/G`), and then to the octave species that fourth or fifth helps articulate (`CGC`).

For example, `C_5` and `G_4` both articulate CGC. Flats are written `b` in octave species, as in `BbFBb`.

The x axis is progress through the piece (0% = start, 100% = end). The y axis is the octave species, bottom to top in CRIM's `sorting_lists.species_octave_order`: EbBbEb, BbFBb, FCF, CGC, GDG, DAD, AEA, EBE, BF#B. The MCP draws the chart in its progress viewer (`ui://charts/progress.html`).

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files, one row per piece |
| `limit_to_entries` | `bool` | No | Keep only leaps that begin a phrase (default `True`, as in CRIM) |
| `show_voice_detail` | `bool` | No | One dot per leap, coloured by voice (default `True`); `False` groups leaps into sections |
| `progress_bins` | `int` | No | Number of sections when `show_voice_detail=False` (default `5`) |
| `octave_order` | `list[str]` | No | A custom bottom-to-top order of octave species |

Provide either `filename`, `filenames`, or both.

### Entries or all leaps

By default (`limit_to_entries=True`), only leaps that begin a phrase count: those at the start, after a rest, or after a fermata. That is where a voice states its modal identity most clearly. Pieces with few rests may have only a handful of entries; the Morley duets have one to three each. When fewer than five leaps are found, a note suggests `limit_to_entries=False`, which keeps every leap.

### Voices or sections

- `show_voice_detail=True`: one dot per leap, coloured by voice (V1 = highest). Hover to see the interval, the fourth or fifth, the measure and the beat.
- `show_voice_detail=False`: each piece is cut into `progress_bins` equal sections (0–20%, 20–40% and so on). Each dot's size shows how many leaps articulate that octave species in that section. Hover to see the intervals and measures.

Leaps CRIM cannot map to an octave species are left out, and a note lists them.

## Return Value

- **Text content:** the title and settings, then each piece's count per octave species and, with voice detail, every leap in order
- **Structured content:** the progress viewer's payload. `categories` are the octave species (bottom to top), `groups` the voices (or one "Leaps" group for sections), and each panel's `points` have `x`, `y`, `group`, `tooltip`, and either `interval`, `species`, `measure` and `beat` (voice detail) or `count`, `section` and `size` (sections). For sections, `x_ticks` labels the section centres.

## Usage

!!! example "Try asking:"
    "Plot the melodic species in Morley_1595_12_Flora_wilt_thou.mei, using every leap"

!!! example "By sections:"
    "Show the melodic species of the first six Morley canzonets in 5 sections, one row per piece"

## Related Tools

- [Species and Cadences](species-cadences.md): melodic species above cadences, on one axis
- [Cadence Progress](cadence-progress.md): where each cadence falls
- [Voice Range Chart](voice-range-chart.md): weighted voice ranges, the other main modal measure
