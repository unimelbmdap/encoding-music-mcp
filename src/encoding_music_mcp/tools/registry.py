"""Tool registry - all tools are registered here."""

from fastmcp.apps import AppConfig

from ..server import mcp
from .metadata import get_mei_metadata
from .discovery import list_available_mei_files
from .key_analysis import analyze_key
from .intervals import (
    get_notes,
    get_melodic_intervals,
    get_harmonic_intervals,
    get_melodic_ngrams,
    count_melodic_ngrams,
    resolve_note_ids_for_highlight,
    get_melodic_ngram_matches,
    get_first_occur_melodic_ngrams,
    get_cadences,
)
from .notation import (
    show_notation,
    show_notation_highlight,
)
from .play_excerpt import load_audio_resource, play_excerpt
from .uploads import register_mei_file_from_path
from .performance import limit_analysis_concurrency, performant_analysis_tool
from .output_schemas import (
    CADENCE_BAR_CHART_OUTPUT_SCHEMA,
    CADENCE_PROGRESS_OUTPUT_SCHEMA,
    VOICE_RANGE_CHART_OUTPUT_SCHEMA,
    INTERVAL_DISTRIBUTION_OUTPUT_SCHEMA,
    NOTE_DISTRIBUTION_OUTPUT_SCHEMA,
    MELODIC_SPECIES_OUTPUT_SCHEMA,
    SPECIES_CADENCES_OUTPUT_SCHEMA,
    CADENCE_RADAR_OUTPUT_SCHEMA,
    LOAD_AUDIO_RESOURCE_OUTPUT_SCHEMA,
    MELODIC_NGRAM_HEATMAP_OUTPUT_SCHEMA,
    PLAY_EXCERPT_OUTPUT_SCHEMA,
    SHOW_NOTATION_HIGHLIGHT_OUTPUT_SCHEMA,
    SHOW_NOTATION_OUTPUT_SCHEMA,
    SONORITY_NGRAM_PROGRESS_OUTPUT_SCHEMA,
    VOICE_RANGES_OUTPUT_SCHEMA,
    WEIGHTED_NOTE_DISTRIBUTION_OUTPUT_SCHEMA,
)
from .visualisation.voice_ranges import plot_voice_ranges
from .visualisation.weighted_note_distribution import plot_weighted_note_distribution
from .visualisation.melodic_ngram_heatmap import plot_melodic_ngram_heatmap
from .visualisation.sonority_ngram_progress import plot_sonority_ngram_progress
from .visualisation.cadence_radar import plot_cadence_radar
from .visualisation.cadence_bar_chart import plot_cadence_bar_chart
from .visualisation.cadence_progress import plot_cadence_progress
from .visualisation.voice_range_chart import plot_voice_range_chart
from .visualisation.interval_distribution import plot_interval_distribution
from .visualisation.note_distribution import plot_note_distribution
from .visualisation.melodic_species import plot_melodic_species
from .visualisation.species_cadences import plot_species_cadences
from .conversation_report import ConversationReport
from .report_replay import replay_report
from .decorators import expose_session_id

# Register all tools here
# To add a new tool: import it, then add mcp.tool()(your_tool) below
mcp.tool()(expose_session_id(list_available_mei_files))
mcp.tool()(expose_session_id(register_mei_file_from_path))
mcp.tool()(expose_session_id(get_mei_metadata))
mcp.tool()(expose_session_id(performant_analysis_tool(analyze_key)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_notes)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_melodic_intervals)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_harmonic_intervals)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_melodic_ngrams)))
mcp.tool()(expose_session_id(performant_analysis_tool(count_melodic_ngrams)))
mcp.tool()(expose_session_id(performant_analysis_tool(resolve_note_ids_for_highlight)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_melodic_ngram_matches)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_cadences)))
mcp.tool(
    app=AppConfig(resource_uri="ui://notation/view.html"),
    output_schema=SHOW_NOTATION_OUTPUT_SCHEMA,
)(expose_session_id(show_notation))
mcp.tool(
    app=AppConfig(resource_uri="ui://notation/highlight.html"),
    output_schema=SHOW_NOTATION_HIGHLIGHT_OUTPUT_SCHEMA,
)(expose_session_id(show_notation_highlight))
mcp.tool(
    app=AppConfig(resource_uri="ui://voice-ranges/view.html"),
    output_schema=VOICE_RANGES_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_voice_ranges)))
mcp.tool(
    app=AppConfig(resource_uri="ui://weighted-note-distribution/view.html"),
    output_schema=WEIGHTED_NOTE_DISTRIBUTION_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_weighted_note_distribution)))
mcp.tool(
    app=AppConfig(resource_uri="ui://melodic-ngram-heatmap/view.html"),
    output_schema=MELODIC_NGRAM_HEATMAP_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_melodic_ngram_heatmap)))
mcp.tool(
    app=AppConfig(resource_uri="ui://sonority-ngram-progress/view.html"),
    output_schema=SONORITY_NGRAM_PROGRESS_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_sonority_ngram_progress)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/radar.html"),
    output_schema=CADENCE_RADAR_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_cadence_radar)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/bar.html"),
    output_schema=CADENCE_BAR_CHART_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_cadence_bar_chart)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/progress.html"),
    output_schema=CADENCE_PROGRESS_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_cadence_progress)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/range.html"),
    output_schema=VOICE_RANGE_CHART_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_voice_range_chart)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/bar.html"),
    output_schema=INTERVAL_DISTRIBUTION_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_interval_distribution)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/bar.html"),
    output_schema=NOTE_DISTRIBUTION_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_note_distribution)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/progress.html"),
    output_schema=MELODIC_SPECIES_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_melodic_species)))
mcp.tool(
    app=AppConfig(resource_uri="ui://charts/progress.html"),
    output_schema=SPECIES_CADENCES_OUTPUT_SCHEMA,
)(expose_session_id(limit_analysis_concurrency(plot_species_cadences)))
mcp.tool()(expose_session_id(performant_analysis_tool(get_first_occur_melodic_ngrams)))
mcp.tool(output_schema=LOAD_AUDIO_RESOURCE_OUTPUT_SCHEMA)(
    expose_session_id(load_audio_resource)
)
mcp.tool(
    app=AppConfig(resource_uri="ui://play_excerpt/v2.html"),
    output_schema=PLAY_EXCERPT_OUTPUT_SCHEMA,
)(expose_session_id(play_excerpt))
mcp.tool()(ConversationReport.get_conversation_report)
mcp.tool()(replay_report)
