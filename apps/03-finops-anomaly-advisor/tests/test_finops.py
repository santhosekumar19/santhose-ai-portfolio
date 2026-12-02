from finops_advisor.supervisor import ExecutiveFinOpsBrief, FinOpsMultiAgentSupervisor


class _StubClient:
    def generate_structured(self, **_kwargs):
        return ExecutiveFinOpsBrief(
            headline="Immediate GPU & DB rightsizing saves $4,130/mo",
            estimated_monthly_savings_usd=0.0,
            priority_actions=["Downsize gpu-node-04", "Downsize db-analytics"],
        )


def test_finops_enforces_exact_savings_math() -> None:
    data = {
        "daily_spend_usd": [100.0, 102.0, 98.0, 500.0],
        "resources": [
            {"id": "vm-1", "sku": "big", "p95_cpu": 5.0, "monthly_cost": 1000.0, "recommended_sku": "small", "new_cost": 250.0}
        ],
    }
    brief = FinOpsMultiAgentSupervisor(client=_StubClient()).run(data)
    assert brief.estimated_monthly_savings_usd == 750.0
