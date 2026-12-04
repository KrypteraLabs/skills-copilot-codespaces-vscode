"""In-memory MVP subscription entitlements and simulated-only billing."""

from __future__ import annotations

import threading
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Mapping

from web3 import Web3


class SubscriptionTier(str, Enum):
    FREE = "free"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


@dataclass(frozen=True)
class TierEntitlements:
    features: frozenset[str]
    max_wallets: int | None
    monthly_alerts: int | None
    requests_per_minute: int
    monthly_api_requests: int

    def __post_init__(self) -> None:
        if self.max_wallets is not None and (
            isinstance(self.max_wallets, bool)
            or not isinstance(self.max_wallets, int)
            or self.max_wallets < 1
        ):
            raise ValueError("max_wallets must be positive or None")
        if self.monthly_alerts is not None and (
            isinstance(self.monthly_alerts, bool)
            or not isinstance(self.monthly_alerts, int)
            or self.monthly_alerts < 1
        ):
            raise ValueError("monthly_alerts must be positive or None")
        if (
            isinstance(self.requests_per_minute, bool)
            or not isinstance(self.requests_per_minute, int)
            or isinstance(self.monthly_api_requests, bool)
            or not isinstance(self.monthly_api_requests, int)
            or self.requests_per_minute < 1
            or self.monthly_api_requests < 1
        ):
            raise ValueError("rate limits must be positive")


DEFAULT_TIER_ENTITLEMENTS: Mapping[SubscriptionTier, TierEntitlements] = {
    SubscriptionTier.FREE: TierEntitlements(
        features=frozenset({"basic_wallet_monitoring", "limited_security_alerts"}),
        max_wallets=1,
        monthly_alerts=25,
        requests_per_minute=30,
        monthly_api_requests=1_000,
    ),
    SubscriptionTier.PROFESSIONAL: TierEntitlements(
        features=frozenset(
            {
                "basic_wallet_monitoring",
                "limited_security_alerts",
                "multiple_wallets",
                "advanced_risk_analysis",
                "security_reports",
                "priority_alerts",
            }
        ),
        max_wallets=10,
        monthly_alerts=None,
        requests_per_minute=120,
        monthly_api_requests=100_000,
    ),
    SubscriptionTier.ENTERPRISE: TierEntitlements(
        features=frozenset(
            {
                "basic_wallet_monitoring",
                "limited_security_alerts",
                "multiple_wallets",
                "advanced_risk_analysis",
                "security_reports",
                "priority_alerts",
                "smart_contract_monitoring",
                "security_api_access",
                "team_dashboards",
                "custom_monitoring_rules",
                "exportable_incident_documentation",
            }
        ),
        max_wallets=100,
        monthly_alerts=None,
        requests_per_minute=600,
        monthly_api_requests=1_000_000,
    ),
}


class EntitlementError(PermissionError):
    """Raised when an account does not have a feature or quota entitlement."""


class RateLimitExceeded(EntitlementError):
    """Raised when a configured API rate or monthly usage limit is reached."""


@dataclass(frozen=True)
class UsageSnapshot:
    organization_id: str
    tier: str
    monthly_api_requests: int
    monthly_alerts: int
    monitored_wallets: int
    requests_in_current_minute: int


@dataclass(frozen=True)
class MockPaymentReceipt:
    receipt_id: str
    status: str
    tier: str
    amount_minor_units: int
    currency: str


class MockPaymentGateway:
    """Return local simulation receipts; never contact or charge a provider."""

    def simulate_subscription(
        self, tier: SubscriptionTier, *, amount_minor_units: int = 0, currency: str = "USD"
    ) -> MockPaymentReceipt:
        if amount_minor_units < 0:
            raise ValueError("amount_minor_units must be zero or greater")
        if len(currency) != 3 or not currency.isalpha():
            raise ValueError("currency must be a three-letter code")
        return MockPaymentReceipt(
            receipt_id=f"mock-{uuid.uuid4()}",
            status="simulated_only",
            tier=tier.value,
            amount_minor_units=amount_minor_units,
            currency=currency.upper(),
        )


class SubscriptionManager:
    """Track local entitlements and API usage without payment credentials."""

    def __init__(
        self,
        tier_entitlements: Mapping[SubscriptionTier, TierEntitlements]
        | None = None,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        payment_gateway: MockPaymentGateway | None = None,
    ) -> None:
        self._tiers = dict(tier_entitlements or DEFAULT_TIER_ENTITLEMENTS)
        if set(self._tiers) != set(SubscriptionTier):
            raise ValueError("Entitlements must be configured for every subscription tier")
        self._clock = clock
        self.payment_gateway = payment_gateway or MockPaymentGateway()
        self._subscriptions: dict[str, SubscriptionTier] = {}
        self._wallets: dict[str, set[str]] = defaultdict(set)
        self._api_monthly: dict[tuple[str, str], int] = defaultdict(int)
        self._alerts_monthly: dict[tuple[str, str], int] = defaultdict(int)
        self._request_times: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = threading.Lock()

    def tier_for(self, organization_id: str) -> SubscriptionTier:
        key = self._organization(organization_id)
        with self._lock:
            return self._subscriptions.get(key, SubscriptionTier.FREE)

    def has_entitlement(self, organization_id: str, feature: str) -> bool:
        tier = self.tier_for(organization_id)
        return feature in self._tiers[tier].features

    def require_entitlement(self, organization_id: str, feature: str) -> None:
        if not self.has_entitlement(organization_id, feature):
            raise EntitlementError(f"Entitlement required: {feature}")

    def set_tier(
        self, organization_id: str, tier: SubscriptionTier | str
    ) -> MockPaymentReceipt:
        """Set a tier using an explicitly simulated receipt, with no real payment."""
        key = self._organization(organization_id)
        selected_tier = SubscriptionTier(tier)
        receipt = self.payment_gateway.simulate_subscription(selected_tier)
        with self._lock:
            self._subscriptions[key] = selected_tier
        return receipt

    def add_wallet(self, organization_id: str, wallet_address: str) -> None:
        key = self._organization(organization_id)
        if not isinstance(wallet_address, str) or not Web3.is_address(wallet_address):
            raise ValueError("wallet_address must be a valid public address")
        wallet_address = Web3.to_checksum_address(wallet_address)
        with self._lock:
            tier = self._subscriptions.get(key, SubscriptionTier.FREE)
            policy = self._tiers[tier]
            wallets = self._wallets[key]
            if wallet_address in wallets:
                return
            if wallets and "multiple_wallets" not in policy.features:
                raise EntitlementError("Multiple wallet monitoring is not available")
            if policy.max_wallets is not None and len(wallets) >= policy.max_wallets:
                raise EntitlementError("Monitored wallet entitlement limit reached")
            wallets.add(wallet_address)

    def record_api_call(self, organization_id: str) -> UsageSnapshot:
        key = self._organization(organization_id)
        now = self._aware_now()
        month_key = now.strftime("%Y-%m")
        with self._lock:
            tier = self._subscriptions.get(key, SubscriptionTier.FREE)
            policy = self._tiers[tier]
            requests = self._request_times[key]
            cutoff = now.timestamp() - 60
            while requests and requests[0].timestamp() <= cutoff:
                requests.popleft()
            monthly_count = self._api_monthly[(key, month_key)]
            if monthly_count >= policy.monthly_api_requests:
                raise RateLimitExceeded("Monthly API request limit reached")
            if len(requests) >= policy.requests_per_minute:
                raise RateLimitExceeded("Per-minute API request limit reached")
            requests.append(now)
            self._api_monthly[(key, month_key)] += 1
            return self._snapshot_locked(key, tier, month_key, len(requests))

    def record_alert(self, organization_id: str) -> UsageSnapshot:
        key = self._organization(organization_id)
        now = self._aware_now()
        month_key = now.strftime("%Y-%m")
        with self._lock:
            tier = self._subscriptions.get(key, SubscriptionTier.FREE)
            policy = self._tiers[tier]
            count_key = (key, month_key)
            current = self._alerts_monthly[count_key]
            if policy.monthly_alerts is not None and current >= policy.monthly_alerts:
                raise EntitlementError("Monthly security alert limit reached")
            self._alerts_monthly[count_key] += 1
            return self._snapshot_locked(
                key, tier, month_key, len(self._request_times[key])
            )

    def usage(self, organization_id: str) -> UsageSnapshot:
        key = self._organization(organization_id)
        now = self._aware_now()
        with self._lock:
            tier = self._subscriptions.get(key, SubscriptionTier.FREE)
            return self._snapshot_locked(
                key,
                tier,
                now.strftime("%Y-%m"),
                len(self._request_times[key]),
            )

    def _snapshot_locked(
        self,
        organization_id: str,
        tier: SubscriptionTier,
        month_key: str,
        requests_in_minute: int,
    ) -> UsageSnapshot:
        return UsageSnapshot(
            organization_id=organization_id,
            tier=tier.value,
            monthly_api_requests=self._api_monthly[(organization_id, month_key)],
            monthly_alerts=self._alerts_monthly[(organization_id, month_key)],
            monitored_wallets=len(self._wallets[organization_id]),
            requests_in_current_minute=requests_in_minute,
        )

    def _aware_now(self) -> datetime:
        now = self._clock()
        if now.tzinfo is None:
            raise ValueError("Subscription clock must return a timezone-aware datetime")
        return now

    @staticmethod
    def _organization(organization_id: str) -> str:
        if (
            not isinstance(organization_id, str)
            or not organization_id.strip()
            or len(organization_id) > 128
        ):
            raise ValueError("organization_id must be 1 to 128 characters")
        return organization_id.strip()
