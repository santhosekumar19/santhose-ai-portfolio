from k8s_triage.graph import TriageDiagnosis, build_triage_graph, scrub_k8s_secrets


class _StubLLM:
    def generate_structured(self, **_kwargs):
        return TriageDiagnosis(
            root_cause="OOMKilled due to 512Mi heap limit",
            severity="P1",
            recommended_command="kubectl rollout undo deployment/checkout-api -n payments-prod",
            requires_rollback=True,
        )


def test_scrubs_secrets() -> None:
    cleaned = scrub_k8s_secrets("ERROR DB_PASSWORD=secret123 pod crashed")
    assert "secret123" not in cleaned
    assert "[REDACTED_K8S_SECRET]" in cleaned


def test_hitl_gate_pauses_and_executes() -> None:
    graph = build_triage_graph(client=_StubLLM())
    cfg = {"configurable": {"thread_id": "t-1"}, "recursion_limit": 6}
    graph.invoke(
        {
            "alert_id": "ALT-1",
            "pod": "checkout-api",
            "namespace": "payments-prod",
            "raw_logs": "OOMKilled DB_PASSWORD=abc",
            "sanitized_logs": "",
            "diagnosis": None,
            "approved": False,
            "execution_status": "PENDING",
        },
        config=cfg,
    )
    snap = graph.get_state(cfg)
    assert snap.next == ("execute_remediation",)

    graph.update_state(cfg, {"approved": True})
    final = graph.invoke(None, config=cfg)
    assert final["execution_status"].startswith("EXECUTED:")
