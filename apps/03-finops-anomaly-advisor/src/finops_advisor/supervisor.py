"""Project 3: LangChain Multi-Agent Cloud FinOps Anomaly & Rightsizing Advisor.

Demonstrates:
- Supervisor orchestration across 3 isolated specialist stages using LangChain Runnables.
- Deterministic z-score anomaly detection and exact savings math in Python (never LLM math).
- Typed Pydantic handoff contracts between specialists.
"""

import statistics
import structlog
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)


class AnomalyReport(BaseModel):
    """Output contract from the AnomalyHunter specialist."""

    has_spike: bool
    latest_spend_usd: float
    baseline_mean_usd: float
    summary: str


class RightsizingPlan(BaseModel):
    """Output contract from the RightsizingSpecialist."""

    total_monthly_savings_usd: float
    actions: list[str] = Field(default_factory=list)


class ExecutiveFinOpsBrief(BaseModel):
    """Final validated brief produced by the ExecutiveWriter specialist."""

    headline: str
    estimated_monthly_savings_usd: float
    priority_actions: list[str]


class FinOpsMultiAgentSupervisor:
    """Coordinates 3 isolated specialist agents using typed Pydantic handoffs."""

    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry("finops-anomaly-advisor")
        self.client = client or SecureOllamaClient()

    def run(self, billing_data: dict) -> ExecutiveFinOpsBrief:
        """Execute the multi-agent FinOps pipeline on a billing export dictionary."""

        def anomaly_hunter(data: dict) -> AnomalyReport:
            # Deterministic z-score check: flag if latest daily spend exceeds mean + 2*stdev
            spends = data["daily_spend_usd"]
            baseline = spends[:-1]
            mean = round(statistics.mean(baseline), 2)
            stdev = statistics.stdev(baseline) if len(baseline) > 1 else 1.0
            latest = spends[-1]
            has_spike = latest > (mean + 2 * stdev)
            logger.info("finops_anomaly_checked", has_spike=has_spike, latest=latest, mean=mean)
            return AnomalyReport(
                has_spike=has_spike,
                latest_spend_usd=latest,
                baseline_mean_usd=mean,
                summary=f"Latest spend ${latest} vs baseline ${mean}",
            )

        def rightsizing_specialist(data: dict) -> RightsizingPlan:
            # Compute exact monthly savings across underutilized VMs/GPUs
            savings = sum(r["monthly_cost"] - r["new_cost"] for r in data["resources"])
            actions = [
                f"Downsize {r['id']} from {r['sku']} to {r['recommended_sku']} "
                f"(save ${r['monthly_cost'] - r['new_cost']:.0f}/mo)"
                for r in data["resources"]
            ]
            return RightsizingPlan(total_monthly_savings_usd=round(savings, 2), actions=actions)

        def executive_writer(inputs: dict) -> ExecutiveFinOpsBrief:
            anomaly: AnomalyReport = inputs["anomaly"]
            plan: RightsizingPlan = inputs["plan"]
            prompt = (
                f"Anomaly: {anomaly.summary} (spike={anomaly.has_spike}).\n"
                f"Rightsizing actions: {plan.actions}. Total savings: ${plan.total_monthly_savings_usd}/mo.\n"
                "Draft a concise ExecutiveFinOpsBrief JSON."
            )
            brief = self.client.generate_structured(
                prompt=prompt,
                response_schema=ExecutiveFinOpsBrief,
                model="llama3.2:latest",
                temperature=0.0,
            )
            # Overwrite LLM number with exact Python-calculated savings to prevent hallucination
            brief.estimated_monthly_savings_usd = plan.total_monthly_savings_usd
            return brief

        chain = RunnableLambda(
            lambda d: {"anomaly": anomaly_hunter(d), "plan": rightsizing_specialist(d)}
        ) | RunnableLambda(executive_writer)
        return chain.invoke(billing_data)
