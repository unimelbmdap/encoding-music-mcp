# Plan: CRIM Chart Tools

This plan brings the bar, radar and progress charts from the CRIM Intervals visualization guide (`intervals/tutorial/17_Visualizations_Summary.md`) into the MCP as tools.

**Out of scope:** melodic n-gram heat maps, sonority n-gram progress plots and the weighted note radar already exist as tools. Melody families (Altair) and networks are left for later.

## Principles

1. **CRIM does the analysis.** Each tool gets its data from the same CRIM method the notebook chart uses (`cadences()`, `voice_ranges()`, `melodic_species()`, `notes()`, `melodic()`, `harmonic()`). The MCP never reads the MEI itself.
2. **The MCP draws the chart.** CRIM's chart functions return Plotly figures, which MCP clients cannot display. Each tool instead builds a JSON payload, and an MCP Apps SVG viewer draws it. The payload logic follows the matching CRIM chart function step by step: the same filtering, grouping, percentages and orders.
3. **Orders and colours come from CRIM.** Orders come from `crim_intervals.sorting_lists`. Colours come from `visualizations.contrasting_colors`, and cadence types use `sorting_lists.cadence_type_colors`, so a piece or a cadence type has the same colour as in the notebooks. Each tool's docstring names its options, and a test keeps those names in step with CRIM.
4. **Settings travel with the chart.** Like CRIM's two-line titles (`_settings_title`), each payload carries a `settings` list (for example `11 cadences · tone order: Fifths · 2 pieces`) that the viewer shows under the title.
5. **One file or many.** Every tool accepts `filename` and/or `filenames`. Pieces are loaded one at a time with `_load_crim_score`, which CRIM caches, so each row keeps its filename. CRIM's corpus methods (`CorpusBase.cadences()` and others) concatenate the same per-piece results.
6. **A text summary is always returned.** Clients without MCP Apps still get the main numbers as text.

## Shared viewers

Rather than one HTML template per tool, four general viewers are driven by the payload:

| Viewer | Draws | Used by |
|---|---|---|
| `ui://charts/radar.html` | Closed polygons over ordered spokes, one per group | cadence radar; later the weighted note radar |
| `ui://charts/bar.html` | Grouped, stacked or faceted bars, with percent or count | cadence bar chart, note distribution, interval distribution |
| `ui://charts/progress.html` | Dots on a 0–1 progress axis against ordered categories, one row per piece, with optional dot size and optional stacked panels | cadence progress, melodic species, species + cadences |
| `ui://charts/range.html` | Horizontal range bars per piece and voice, with reference lines | weighted voice ranges |

Each viewer takes a common header (`title`, `subtitle`, `settings`, `scores`), plus `series` or `groups` with colours, and ordered `categories`.

## The tools, in build order

Each tool is built, tested and documented before the next one starts.

### 1. `plot_cadence_radar` (radar viewer): done

[Docs](../tools/visualisation/cadence-radar.md). This step also built `ui://charts/radar.html` and `tools/visualisation/_crim_chart_common.py`.

- **Data:** `piece.cadences()`, keeping rows with a `Tone`
- **CRIM model:** `viz.cadence_radar`
- **Options:**
  - `tone_ordering`: `"diatonic"` (default), `"fifths"`, `"thirds"`, `"chromatic"` from `sorting_lists.cadence_tone_orders`, or a custom list. Tones not in the order are added at the end.
  - `group_by`: `"title"` (default) or `"composer"`, plus `"final"` using `cadences(include_final=True)`
  - `limit_to_active` (default True)
- **Values:** the percentage of each group's cadences on each tone, with counts kept for hover

### 2. `plot_cadence_bar_chart` (bar viewer): done

[Docs](../tools/visualisation/cadence-bar-chart.md). This step also built `ui://charts/bar.html` (grouped bars; stacked and faceted layouts to be added with tool 5) and `tools/visualisation/_cadence_common.py`, now shared with the radar.

- **Data:** `piece.cadences()`
- **CRIM model:** `viz.cadence_bar_chart`
- **Options:**
  - `by`: `"type"` (cadence type, in `cadence_type_order`) or `"tone"` (in `tone_ordering`)
  - `percent`: True by default; False gives counts
  - `group_by`: `"title"`, `"composer"` or `"final"`
- **Rules:**
  - Rows CRIM could not classify (no `CadType`, and usually no `Tone`) are left out of both, as in CRIM, with a note.
  - Cadences with a type but no tone (evaded or abandoned without a goal) count for `by="type"`, and are left out of `by="tone"` with a note saying how many. In the Morley canzonets, evaded cadences do have tones.
  - A single piece shown by type colours each bar by cadence type. Otherwise there is one colour per group.

### 3. `plot_cadence_progress` (progress viewer): done

[Docs](../tools/visualisation/cadence-progress.md). This step also built `ui://charts/progress.html`, which already accepts an optional dot `size` and per-panel `categories` for tools 7 and 8.

- **Data:** `piece.cadences()`
- **CRIM model:** `viz.cadence_progress`
- **Layout:**
  - x axis: `Progress` (0–1)
  - y axis: tone, ordered from flats at the bottom upward using `cadence_progress_tone_order`
  - colour: cadence type, from `cadence_type_colors`
  - one row per piece for several files
- **Option added beyond CRIM:** `tone_ordering`, with `"flats_to_sharps"` (CRIM's default) or any of `cadence_tone_orders`, or a custom list
- **Hover:** measure, beat, type and tone
- **Possible later variant:** CRIM's tone × type bubble chart (the "Something you might try" chart), as `plot_cadence_tone_type`

### 4. `plot_voice_range_chart` (range viewer): done

[Docs](../tools/visualisation/voice-range-chart.md). A separate tool, so `plot_voice_ranges` stays as it is. This step also built `ui://charts/range.html`. Added beyond CRIM: `top_n=None` for the full range, a `voices` filter, and piece lists that may name filenames as well as titles. The text-only `get_voice_ranges` was not needed: the chart's text summary lists every range.

- **Data:** `piece.voice_ranges(top_n=7)`. Each range runs from the lowest to the highest of the voice's `top_n` most prominent pitches, ranked by duration.
- **CRIM model:** `viz.voice_range_chart`
- **Options:**
  - `top_n`
  - `final`: filter to one final
  - `piece_order`: `"mass"`, `"range"`, `"alpha"`, `"given"` or a list of titles
  - `sort_voice`: default `"2"`
- **Reference lines:** taken from `sorting_lists._RANGE_REFERENCE_BY_FINAL` when the pieces share one final
- **Pitch positions:** from `sorting_lists.pitch_order`, replacing the MCP's own MIDI helpers
- **Text-only tool:** add `get_voice_ranges`

### 5. `plot_note_distribution` (bar viewer): done

[Docs](../tools/visualisation/note-distribution.md). Shares `tools/visualisation/_bar_common.py` with the interval chart (grouping, percentages, stacking, custom orders). Built with `weight_by_duration` (checked against `note_weights`), `combine_unisons`, and the same `group_by`, `layout` and `percent` options as tool 6.

- **Data:** `piece.notes()`, counting pitch (with octave) per voice
- **CRIM model:** the tutorial's "Bar Graphs of Notes in Each Voice" (the CRIM recipe is reproduced, since there is no single viz function)
- **Options:**
  - `layout`: `"facet"` (one small chart per voice) or `"stacked"`
  - `include_rests`
  - `order`: `"pitch"` (`sort_pitch_values` / `pitch_order`), `"recta"` (`recta_order`) or a custom list
  - several files combined into one corpus chart
- **Possible option:** weight by duration instead of counting attacks, using `durations()`, to match `note_weights`

### 6. `plot_interval_distribution` (bar viewer): done

[Docs](../tools/visualisation/interval-distribution.md). Built before tool 5, at the user's request. This step added the bar viewer's `stacked` and `facet` layouts. Added beyond the tutorials: `group_by` (`"voice"`, `"title"`, `"composer"`, `"none"`), a `grouped` layout, `percent`, and `interval_order` for choosing a subset.

- **Data:** `piece.melodic(kind=…, compound=…, directed=…)` or `piece.harmonic(…)`
- **CRIM model:** the bar charts in tutorials 06 and 07
- **Options:**
  - `interval_type`: `"melodic"` or `"harmonic"`
  - `kind`, `compound`, `directed`
  - `layout`: facet by voice (or voice pair), or stacked
  - `include_rests`
- **Order:** `sorting_lists.sort_interval_values` / `interval_order_quality`

### 7. `plot_melodic_species` (progress viewer): done

[Docs](../tools/visualisation/melodic-species.md). The progress viewer gained section ticks (`x_ticks`) and sized dots. Added beyond CRIM: `octave_order`, and a note suggesting `limit_to_entries=False` when entries give fewer than five leaps (the Morley duets have one to three). The text-only `get_melodic_species` was not needed: the chart's text summary lists every leap.

- **Data:** `piece.melodic_species(limit_to_entries=…)`
- **CRIM model:** `viz.plot_species`
- **Layout:** x axis `Progress`; y axis octave species in `species_octave_order` (bottom to top)
- **Options:**
  - `show_voice_detail`: True gives one dot per leap, coloured by voice. False cuts the piece into `progress_bins` sections (default 5), with dot size showing the number of leaps.
  - `limit_to_entries`: default True, meaning only leaps after a rest
- **Text-only tool:** add `get_melodic_species`

### 8. `plot_species_cadences` (progress viewer, two panels): done

[Docs](../tools/visualisation/species-cadences.md). The progress viewer gained legend sections, diamond markers and per-panel y labels. `title` matches a piece's title or filename.

- **Data:** `melodic_species()` and `cadences()` for the same pieces
- **CRIM model:** `viz.plot_species_cadences`
- **Layout:** species above and cadences below, on one shared progress axis, two panels per piece
- **Option:** `title` to show one piece from several

## Shared work before or alongside tool 1

- A small helper module (`tools/visualisation/_crim_chart_common.py`) for:
  - resolving file names
  - loading each piece once
  - the CRIM ordering rule (`order` plus any extras found in the data, sorted, at the end)
  - CRIM colours
  - score labels
  - the settings line
- The radar, bar, progress and range viewer templates, each built when its first tool needs it
- Output schemas and `AppConfig` registration for each tool
- For each tool:
  - tests that compare payload numbers with CRIM's own data
  - a test that keeps option names in step with `sorting_lists`
  - a docs page under `docs/tools/visualisation/`
  - a row in `docs/api-reference.md`

## Questions to settle along the way

- **Test pieces:** cadence and species charts suit Renaissance polyphony. Among the built-in files that means the Morley canzonets. Should the tools also accept CRIM URLs (`https://crimproject.org/mei/…`), as the notebooks do? That would give access to the CRIM models and Masses used in the tutorial.
- **Splitting CRIM's chart functions:** CRIM could separate each chart function into a data step and a drawing step (for example `cadence_radar_data()` returning the tidy table that `cadence_radar()` plots). The MCP could then call the data step directly instead of reproducing it. See [Future Ideas](future-ideas.md).
- **Moving the weighted note radar:** once the generic radar viewer exists, should `plot_weighted_note_distribution` move to it?
