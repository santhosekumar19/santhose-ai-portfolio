from vendor_soc2_crew.crew import ControlAssessment, VendorSOC2Crew


class _StubClient:
    def generate_structured(self, **_kwargs):
        return ControlAssessment(
            vendor_name="NovaMetrics SaaS",
            missing_controls=["Mandatory Admin MFA", "Active SOC2 Type II"],
            risk_rating="HIGH",
            ciso_memo="Contact sec@novametrics.io before onboarding.",
        )


def test_scrubs_pii_in_ciso_memo() -> None:
    res = VendorSOC2Crew(client=_StubClient()).evaluate("NovaMetrics SaaS", "email sec@novametrics.io", ["MFA"])
    assert res.risk_rating == "HIGH"
    assert "sec@novametrics.io" not in res.ciso_memo
