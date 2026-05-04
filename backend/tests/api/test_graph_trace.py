from backend.app.api.graph_trace import build_trace_response


def test_build_trace_response_flags_completed_trace_without_timeline() -> None:
    trace = build_trace_response(
        {
            "session_id": "session-1",
            "graph_meta": {
                "status": "completed",
                "stages": {
                    "generate_response": {
                        "node": "generate_response",
                        "status": "response_generated",
                    }
                },
            },
        }
    )

    warning_codes = {warning.code for warning in trace.warnings}
    assert "empty_timeline_completed" in warning_codes
    assert "missing_latest_node" in warning_codes
    assert "missing_persistence_stage" in warning_codes


def test_build_trace_response_flags_missing_stage_map_for_nonempty_timeline() -> None:
    trace = build_trace_response(
        {
            "job_id": "job-1",
            "graph_meta": {
                "status": "completed",
                "latest_node": "persist_results",
                "timeline": [
                    {
                        "node": "persist_results",
                        "status": "persisted",
                        "duration_ms": 12,
                    }
                ],
            },
        }
    )

    warning_codes = {warning.code for warning in trace.warnings}
    assert "missing_stage_map" in warning_codes
    assert "missing_persistence_stage" not in warning_codes
