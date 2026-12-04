from datetime import datetime, timedelta, timezone

import pytest

from security.subscriptions import (
    EntitlementError,
    RateLimitExceeded,
    SubscriptionManager,
    SubscriptionTier,
)

WALLET_ONE = "0x00000000000000000000000000000000000000a1"
WALLET_TWO = "0x00000000000000000000000000000000000000b2"


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now


def test_free_tier_has_one_wallet_and_limited_alerts() -> None:
    manager = SubscriptionManager()
    manager.add_wallet("org-free", WALLET_ONE)
    with pytest.raises(EntitlementError, match="Multiple wallet"):
        manager.add_wallet("org-free", WALLET_TWO)
    for _ in range(25):
        manager.record_alert("org-free")
    with pytest.raises(EntitlementError, match="alert limit"):
        manager.record_alert("org-free")


def test_professional_and_enterprise_features_are_entitled() -> None:
    manager = SubscriptionManager()
    pro_receipt = manager.set_tier("org-pro", SubscriptionTier.PROFESSIONAL)
    assert pro_receipt.status == "simulated_only"
    manager.add_wallet("org-pro", WALLET_ONE)
    manager.add_wallet("org-pro", WALLET_TWO)
    assert manager.has_entitlement("org-pro", "security_reports")
    assert not manager.has_entitlement("org-pro", "team_dashboards")
    with pytest.raises(EntitlementError, match="security_api_access"):
        manager.require_entitlement("org-pro", "security_api_access")

    enterprise_receipt = manager.set_tier("org-enterprise", "enterprise")
    assert enterprise_receipt.status == "simulated_only"
    assert manager.has_entitlement("org-enterprise", "team_dashboards")
    assert manager.has_entitlement(
        "org-enterprise", "exportable_incident_documentation"
    )
    manager.require_entitlement("org-enterprise", "security_api_access")


def test_rate_and_monthly_usage_are_tracked_and_configurable() -> None:
    clock = Clock()
    manager = SubscriptionManager(clock=clock)
    for _ in range(30):
        manager.record_api_call("org")
    with pytest.raises(RateLimitExceeded, match="Per-minute"):
        manager.record_api_call("org")
    assert manager.usage("org").monthly_api_requests == 30

    clock.now += timedelta(seconds=61)
    manager.record_api_call("org")
    assert manager.usage("org").requests_in_current_minute == 1


def test_invalid_organization_and_wallet_inputs_are_rejected() -> None:
    manager = SubscriptionManager()
    with pytest.raises(ValueError):
        manager.record_api_call(" ")
    with pytest.raises(ValueError):
        manager.add_wallet("org", "")
