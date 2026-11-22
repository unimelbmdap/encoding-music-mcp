# Future Development Ideas

Ideas that came up while building the MCP tools, with what we know so far. Some need changes in CRIM Intervals (`crim_intervals`), and some can be done in the MCP alone.

The general direction is for the MCP to rely on CRIM Intervals for analysis, so that it never reads the MEI a second time and stays consistent with CRIM notebooks. The MCP keeps only the presentation layer: its JSON payloads and its MCP Apps SVG viewers.

## CRIM Intervals changes

### Per-voice note weights

`ImportedPiece.note_weights()` and `CorpusBase.note_weights()` return one row per pitch class per piece, because the voice is dropped when durations are summed.

- **Current workaround in the MCP:** `plot_weighted_note_distribution(group_by="staff")` builds per-voice weights itself from `piece.notes()`, `piece.durations()` and `sorting_lists.extract_letter`, following the same steps as `note_weights`.
- **Proposal:** add a `by_voice=False` option to `note_weights` that keeps a `Voice` column, numbered as in `voice_ranges` (`numberParts`, `'1'` = highest), and also expose it on `CorpusBase.note_weights`. `radar_note_plot(color_grouping='Voice')` would then work in notebooks too.
- **Then:** replace the MCP workaround (`_score_weight_groups` in `tools/visualisation/weighted_note_distribution.py`) with that option.

### Chords and more than one voice on a staff

CRIM's `_getPartSeries` keeps only the top note of a chord (`max(noteOrRest.notes)`). Because of this, `notes()`, `durations()`, `note_weights()` and everything built on them ignore the lower notes of a chord.

- This rarely matters for the CRIM repertoire, which mostly has one voice per staff.
- It does matter for keyboard music and for staves that hold two voices or chords, such as the Bach inventions and the Bartók Mikrokosmos pieces among the built-in files.
- The old MCP version of the weighted-note tool, which read the MEI directly, counted every note of a chord. After moving to CRIM, those pieces will show slightly different weights.
- **Options to consider in CRIM:** an opt-in setting that counts all chord notes (for weights), or splitting a staff's layers into separate voices before analysis.
- This isn't a priority now, but it would make the tools more useful beyond Renaissance polyphony.

### Separating data preparation from drawing in CRIM's charts

Each chart function in `crim_intervals/visualizations.py` prepares its data (filtering, grouping, percentages, orders) and then builds a Plotly figure in the same function. The MCP can't display Plotly, so each MCP chart tool repeats the preparation step. `plot_cadence_radar`, for example, reproduces `cadence_radar` step by step, and a test checks that the numbers still match.

- **Proposal:** give each chart a separate data function, such as `cadence_radar_data()` returning the tidy table that `cadence_radar()` plots. The MCP would call it directly, so the two could never drift apart.
- **Related:** make `_ordered_with_extras` (CRIM's rule of "the order, plus any extras found, sorted at the end") a public helper in `sorting_lists`.
- **Plan:** see [CRIM Chart Tools Plan](crim-chart-tools-plan.md).

## MCP tool ideas

### Weighted (modal) voice ranges

`plot_voice_ranges` currently reports each staff's absolute lowest and highest notes. It reads them from `get_notes` and converts them to MIDI with its own helpers. A single brief excursion can therefore stretch the range.

CRIM already has the range measure used to tell modal types apart:

- `ImportedPiece.voice_ranges(top_n=7, number_parts=True, include_final=True)` returns, for each voice, the lowest and highest of the `top_n` pitches that take up the most time. The columns are `Voice`, `Final`, `LowestNote`, `HighestNote` and `Range`.
- `CorpusBase.voice_ranges(top_n=7, final=None, voices=None)` does the same across a corpus, with filters by final and by voice.
- `corpus_tools.find_mode_range` is the older helper for the same idea.
- `sorting_lists._RANGE_REFERENCE_BY_FINAL` gives modally significant guide pitches for each final (for example `'G': ['D3', 'G3', 'D4', 'G4', 'D5', 'G5']`).
- `sorting_lists.pitch_order` and `recta_order` are the octave-aware pitch orders for sorting.
- `visualizations.voice_range_chart` is CRIM's Plotly version of the chart.

**Proposal:**

- Add a weighted mode to `plot_voice_ranges` (for example `method="weighted"` and `top_n=7`), or a separate tool, built on `voice_ranges`. It would accept one or more files and allow filtering by final.
- Draw the `_RANGE_REFERENCE_BY_FINAL` guide lines in the SVG viewer.
- Replace the MCP's own MIDI conversion with CRIM's `pitch_order`.
- Mention the available orders and reference sets in the tool docstrings so they show up in the tool descriptions MCP clients see.

### Using `sorting_lists` more widely

`plot_weighted_note_distribution` now takes its pitch-class orders from `sorting_lists.note_pitch_class_orders`. A test checks that the names in the docstring match CRIM's list. Other tools could do the same:

- **Melodic and harmonic interval tables, and n-gram counts:** `interval_order_quality`, `sort_interval_values` and `unique_interval_values`
- **Cadence tools:** `cadence_tone_orders` (Diatonic, Fifths, Thirds, Chromatic), `cadence_type_order`, `cadence_type_colors` and `cadence_progress_tone_order`
- **Future melodic species tools:** `species_octave_order`, `species_four_five_dict` and `species_octave_dict`

**Convention:** import `sorting_lists` inside the tool function, not at module level, so the server still starts without loading CRIM. Name the available lists in the docstring, and add a test that the names stay in step with CRIM.
