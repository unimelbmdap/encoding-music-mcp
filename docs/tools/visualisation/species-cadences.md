# Species and Cadences

The `plot_species_cadences` tool shows a piece's melodic species and its cadences on one progress axis. You can see whether the octave species stated in the melodies match the tones of the cadences, and how both change through the piece.

It reproduces CRIM Intervals' `visualizations.plot_species_cadences`, using `ImportedPiece.melodic_species()` and `ImportedPiece.cadences()`. Each piece gets two panels:

- **Above, melodic species:** one dot per leap, coloured by voice, with octave species in CRIM's `species_octave_order` (see [Melodic Species](melodic-species.md))
- **Below, cadences:** one diamond per cadence, coloured by type from CRIM's `cadence_type_colors`, with tones flats-to-sharps from `cadence_progress_tone_order` (see [Cadence Progress](cadence-progress.md))

With several pieces, each gets its own pair of panels, and every panel uses the same octave species and tones so they can be compared. The legend has a section for voices and one for cadence types; click any entry to hide or show it in every panel.

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `filename` | `str` | Conditionally | One MEI file |
| `filenames` | `list[str]` | Conditionally | Several MEI files, two panels per piece |
| `title` | `str` | No | Show only this piece, matched against its title or filename |
| `limit_to_entries` | `bool` | No | Keep only leaps that begin a phrase (default `True`, as in CRIM); `False` keeps every leap |

Provide either `filename`, `filenames`, or both.

The Morley duets have few rests, so `limit_to_entries=True` finds only one to three leaps in each. Use `limit_to_entries=False` for a fuller picture.

## Return Value

- **Text content:** the title and settings, then each panel's leaps and cadences in order
- **Structured content:** the progress viewer's payload. `panels` alternate species and cadences for each piece, each with its own `categories` and `y_label` (`"Octave"` or `"Tone"`). `groups` lists the voices (`section: "Voice"`), then the cadence types (`section: "Cadence Type"`, `shape: "diamond"`).

## Usage

!!! example "Try asking:"
    "Show the melodic species and cadences of Morley_1595_12_Flora_wilt_thou.mei together, using every leap"

!!! example "One piece from several:"
    "Plot species and cadences for 'Go ye my canzonettes' from the Morley canzonets"

## Related Tools

- [Melodic Species](melodic-species.md): the species panel on its own, with a sections view
- [Cadence Progress](cadence-progress.md): the cadence panel on its own
