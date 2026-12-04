"""Explainable, advisory-only blockchain threat detection rules."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Iterable, Mapping

from web3 import Web3

from monitoring.engine import Alert, MonitorConfig, Network

UINT256_MAX = 2**256 - 1
MAX_TRACKED_WALLETS = 500
MAX_OBSERVATIONS_PER_WALLET = 100


@dataclass(frozen=True)
class Finding:
    timestamp: str
    network: str
    transaction_hash: str
    address: str
    detection_rule: str
    supporting_evidence: tuple[Mapping[str, str | int | bool], ...]
    risk_score: int
    confidence_level: float
    recommended_action: str
    classification: str
    evidence_status: str = "observed_blockchain_event"

    def __post_init__(self) -> None:
        if isinstance(self.risk_score, bool) or not isinstance(self.risk_score, int):
            raise ValueError("risk_score must be an integer")
        if not 0 <= self.risk_score <= 100:
            raise ValueError("risk_score must be between 0 and 100")
        if isinstance(self.confidence_level, bool) or not isinstance(
            self.confidence_level, (float, int)
        ):
            raise ValueError("confidence_level must be numeric")
        if not 0 <= self.confidence_level <= 1:
            raise ValueError("confidence_level must be between 0 and 1")
        try:
            Network(self.network)
        except ValueError as exc:
            raise ValueError(f"Unsupported network: {self.network}") from exc
        try:
            timestamp = datetime.fromisoformat(self.timestamp)
        except (TypeError, ValueError) as exc:
            raise ValueError("timestamp must be ISO-8601") from exc
        if timestamp.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
        if not _is_transaction_hash(self.transaction_hash):
            raise ValueError("transaction_hash must be a 32-byte hex string")
        if not Web3.is_address(self.address):
            raise ValueError("address must be a valid blockchain address")
        if self.classification not in {"confirmed_event", "suspected_threat"}:
            raise ValueError("Unsupported finding classification")
        if self.evidence_status not in {
            "confirmed_blockchain_event",
            "observed_blockchain_event",
            "derived_pattern",
        }:
            raise ValueError("Unsupported evidence status")


@dataclass(frozen=True)
class ThreatIntelIndicator:
    address: str
    source_id: str
    evidence_reference: str

    def __post_init__(self) -> None:
        if not Web3.is_address(self.address):
            raise ValueError("Threat intelligence address is invalid")
        if not self.source_id.strip() or not self.evidence_reference.strip():
            raise ValueError("Threat intelligence source and evidence are required")


@dataclass(frozen=True)
class TransactionObservation:
    network: str
    transaction_hash: str
    wallet_address: str
    destination_address: str | None
    value_wei: int
    observed_at: datetime
    outgoing: bool
    finality_status: str = "observed"

    def __post_init__(self) -> None:
        try:
            Network(self.network)
        except ValueError as exc:
            raise ValueError(f"Unsupported network: {self.network}") from exc
        if not Web3.is_address(self.wallet_address):
            raise ValueError("wallet_address is invalid")
        if self.destination_address is not None and not Web3.is_address(
            self.destination_address
        ):
            raise ValueError("destination_address is invalid")
        if isinstance(self.value_wei, bool) or not isinstance(self.value_wei, int):
            raise ValueError("value_wei must be an integer")
        if self.value_wei < 0:
            raise ValueError("value_wei must be zero or greater")
        if not _is_transaction_hash(self.transaction_hash):
            raise ValueError("transaction_hash must be a 32-byte hex string")
        if self.observed_at.tzinfo is None:
            raise ValueError("observed_at must include a timezone")
        if not isinstance(self.outgoing, bool):
            raise ValueError("outgoing must be a boolean")
        if self.finality_status not in {"observed", "confirmation_depth_met"}:
            raise ValueError("Unsupported finality status")


@dataclass(frozen=True)
class DetectionConfig:
    approved_threat_sources: frozenset[str] = frozenset()
    threat_indicators: tuple[ThreatIntelIndicator, ...] = ()
    expected_owners: Mapping[str, str] = field(default_factory=dict)
    expected_proxy_admins: Mapping[str, str] = field(default_factory=dict)
    expected_implementations: Mapping[str, str] = field(default_factory=dict)
    allowed_operators: Mapping[str, frozenset[str]] = field(default_factory=dict)
    allowed_spenders: Mapping[str, frozenset[str]] = field(default_factory=dict)
    abnormal_transaction_count: int = 5
    abnormal_window_seconds: int = 600
    wallet_drain_transaction_count: int = 3
    wallet_drain_threshold_wei: int = 5 * 10**18

    def __post_init__(self) -> None:
        if (
            isinstance(self.abnormal_transaction_count, bool)
            or not isinstance(self.abnormal_transaction_count, int)
            or self.abnormal_transaction_count < 2
        ):
            raise ValueError("abnormal_transaction_count must be at least 2")
        if (
            isinstance(self.abnormal_window_seconds, bool)
            or not isinstance(self.abnormal_window_seconds, int)
            or self.abnormal_window_seconds < 1
        ):
            raise ValueError("abnormal_window_seconds must be positive")
        if (
            isinstance(self.wallet_drain_transaction_count, bool)
            or not isinstance(self.wallet_drain_transaction_count, int)
            or self.wallet_drain_transaction_count < 2
        ):
            raise ValueError("wallet_drain_transaction_count must be at least 2")
        if (
            isinstance(self.wallet_drain_threshold_wei, bool)
            or not isinstance(self.wallet_drain_threshold_wei, int)
            or self.wallet_drain_threshold_wei < 1
        ):
            raise ValueError("wallet_drain_threshold_wei must be positive")
        for mapping_name in (
            "expected_owners",
            "expected_proxy_admins",
            "expected_implementations",
            "allowed_operators",
            "allowed_spenders",
        ):
            mapping = getattr(self, mapping_name)
            for address, values in mapping.items():
                if not Web3.is_address(address):
                    raise ValueError(f"Invalid address in {mapping_name}: {address}")
                address_values = (values,) if isinstance(values, str) else values
                if any(not Web3.is_address(value) for value in address_values):
                    raise ValueError(f"Invalid address value in {mapping_name}")


def _is_transaction_hash(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 66 or not value.startswith("0x"):
        return False
    try:
        int(value[2:], 16)
    except ValueError:
        return False
    return True


def _topic_address(topic: str) -> str:
    value = topic.removeprefix("0x")
    if len(value) != 64:
        raise ValueError("Address topic must be 32 bytes")
    address = "0x" + value[-40:]
    if not Web3.is_address(address):
        raise ValueError("Address topic does not contain a valid address")
    return Web3.to_checksum_address(address)


def _split_topics(alert: Alert) -> list[str]:
    topics = alert.details.get("topics", "")
    if not isinstance(topics, str) or not topics:
        return []
    return [topic for topic in topics.split(",") if topic]


def _decode_uint256(data: str) -> int:
    if not isinstance(data, str) or not data.startswith("0x"):
        raise ValueError("Event data must be hex encoded")
    try:
        value = bytes.fromhex(data[2:])
    except ValueError as exc:
        raise ValueError("Event data must be hex encoded") from exc
    if len(value) != 32:
        raise ValueError("Expected one 32-byte event value")
    return int.from_bytes(value, "big")


def _canonical_address_mapping(mapping: Mapping[str, str]) -> dict[str, str]:
    return {
        Web3.to_checksum_address(address).lower(): Web3.to_checksum_address(value).lower()
        for address, value in mapping.items()
    }


def _canonical_address_sets(
    mapping: Mapping[str, Iterable[str] | str],
) -> dict[str, frozenset[str]]:
    result: dict[str, frozenset[str]] = {}
    for address, values in mapping.items():
        iterable = (values,) if isinstance(values, str) else values
        result[Web3.to_checksum_address(address).lower()] = frozenset(
            Web3.to_checksum_address(value).lower() for value in iterable
        )
    return result


class ThreatDetectionEngine:
    """Classify observed events and suspected risks; never execute actions."""

    def __init__(
        self,
        monitor_config: MonitorConfig,
        detection_config: DetectionConfig | None = None,
        *,
        clock=lambda: datetime.now(timezone.utc),
    ) -> None:
        self.monitor_config = monitor_config
        self.config = detection_config or DetectionConfig()
        self._clock = clock
        self._expected_owners = _canonical_address_mapping(self.config.expected_owners)
        self._expected_proxy_admins = _canonical_address_mapping(
            self.config.expected_proxy_admins
        )
        self._expected_implementations = _canonical_address_mapping(
            self.config.expected_implementations
        )
        self._allowed_operators = _canonical_address_sets(self.config.allowed_operators)
        self._allowed_spenders = _canonical_address_sets(self.config.allowed_spenders)
        self._indicators: dict[str, list[ThreatIntelIndicator]] = defaultdict(list)
        approved_sources = self.config.approved_threat_sources
        for indicator in self.config.threat_indicators:
            if indicator.source_id in approved_sources:
                address = Web3.to_checksum_address(indicator.address).lower()
                self._indicators[address].append(indicator)
        self._observations: dict[str, deque[TransactionObservation]] = {}

    def analyze_alert(self, alert: Alert) -> tuple[Finding, ...]:
        """Analyze a normalized monitoring alert without changing chain state."""
        findings: list[Finding] = []
        topics = _split_topics(alert)
        contract = str(alert.details.get("contract", ""))
        contract_key = contract.lower()

        if alert.event_type == "erc20_approval" and len(topics) >= 3:
            owner, spender = _topic_address(topics[1]), _topic_address(topics[2])
            amount = _decode_uint256(str(alert.details.get("data", "")))
            if amount == UINT256_MAX:
                findings.append(
                    self._finding(
                        alert,
                        address=owner,
                        rule="unlimited_token_approval",
                        score=90,
                        confidence=0.99,
                        evidence=(
                            {
                                "event": "Approval",
                                "token_contract": contract,
                                "owner": owner,
                                "spender": spender,
                                "amount": str(amount),
                                "unlimited": True,
                            },
                        ),
                        recommendation=(
                            "Verify the spender and business need using a trusted "
                            "interface; if unexpected, have the wallet owner review "
                            "and revoke the allowance manually."
                        ),
                    )
                )
            elif (
                amount > 0
                and spender.lower()
                not in self._allowed_spenders.get(owner.lower(), frozenset())
            ):
                if owner.lower() in self._allowed_spenders:
                    findings.append(
                        self._finding(
                            alert,
                            address=owner,
                            rule="unexpected_token_spender",
                            score=75,
                            confidence=0.86,
                            evidence=(
                                {
                                    "token_contract": contract,
                                    "owner": owner,
                                    "spender": spender,
                                    "allowlist_configured": True,
                                },
                            ),
                            recommendation=(
                                "Confirm the spender with the wallet owner and "
                                "review token allowance using a trusted interface."
                            ),
                        )
                    )

        elif alert.event_type == "nft_operator_approval" and len(topics) >= 3:
            owner, operator = _topic_address(topics[1]), _topic_address(topics[2])
            approved = _decode_uint256(str(alert.details.get("data", ""))) == 1
            expected = self._allowed_operators.get(owner.lower())
            if approved and expected is not None and operator.lower() not in expected:
                findings.append(
                    self._finding(
                        alert,
                        address=owner,
                        rule="unexpected_wallet_permission",
                        score=85,
                        confidence=0.94,
                        evidence=(
                            {
                                "event": "ApprovalForAll",
                                "collection_contract": contract,
                                "owner": owner,
                                "operator": operator,
                                "approved": True,
                            },
                        ),
                        recommendation=(
                            "Ask the wallet owner to verify the operator; if "
                            "unauthorized, revoke the approval manually through "
                            "a trusted wallet or marketplace interface."
                        ),
                    )
                )

        elif alert.event_type == "nft_token_approval" and len(topics) >= 4:
            owner, approved_address = (
                _topic_address(topics[1]),
                _topic_address(topics[2]),
            )
            expected = self._allowed_operators.get(owner.lower())
            if (
                approved_address.lower()
                != "0x0000000000000000000000000000000000000000"
                and expected is not None
                and approved_address.lower() not in expected
            ):
                findings.append(
                    self._finding(
                        alert,
                        address=owner,
                        rule="unexpected_wallet_permission",
                        score=82,
                        confidence=0.92,
                        evidence=(
                            {
                                "event": "Approval",
                                "collection_contract": contract,
                                "owner": owner,
                                "approved_address": approved_address,
                                "token_id": int(topics[3], 16),
                            },
                        ),
                        recommendation=(
                            "Verify the token-specific approval with the wallet "
                            "owner and revoke it manually if it is unauthorized."
                        ),
                    )
                )

        elif alert.event_type == "ownership_change" and len(topics) >= 3:
            previous_owner, new_owner = (
                _topic_address(topics[1]),
                _topic_address(topics[2]),
            )
            expected = self._expected_owners.get(contract_key)
            unexpected = expected is not None and new_owner.lower() != expected
            findings.append(
                self._finding(
                    alert,
                    address=contract,
                    rule="suspicious_contract_ownership_change",
                    score=85 if unexpected else 25,
                    confidence=0.95 if expected is not None else 0.72,
                    classification="suspected_threat" if unexpected else "confirmed_event",
                    evidence=(
                        {
                            "event": "OwnershipTransferred",
                            "previous_owner": previous_owner,
                            "new_owner": new_owner,
                            "expected_owner_configured": expected is not None,
                            "expected_owner": expected or "",
                        },
                    ),
                    recommendation=(
                        "Verify the change with the contract owner and review "
                        "recent administrative activity before taking action."
                        if unexpected
                        else "Verify and record this ownership change against "
                        "the expected change-management process."
                    ),
                )
            )

        elif alert.event_type in {"proxy_upgrade", "beacon_upgrade"} and len(topics) >= 2:
            implementation = _topic_address(topics[1])
            expected = self._expected_implementations.get(contract_key)
            unexpected = expected is not None and implementation.lower() != expected
            findings.append(
                self._finding(
                    alert,
                    address=contract,
                    rule="unexpected_proxy_implementation_upgrade",
                    score=90 if unexpected else 30,
                    confidence=0.96 if expected is not None else 0.72,
                    classification="suspected_threat" if unexpected else "confirmed_event",
                    evidence=(
                        {
                            "event": alert.event_type,
                            "proxy_contract": contract,
                            "new_implementation": implementation,
                            "expected_implementation_configured": expected is not None,
                            "expected_implementation": expected or "",
                        },
                    ),
                    recommendation=(
                        "Confirm the implementation change through the approved "
                        "change process and inspect the implementation before "
                        "users interact with the proxy."
                    ),
                )
            )

        elif alert.event_type == "proxy_admin_change" and len(topics) >= 3:
            previous_admin, new_admin = (
                _topic_address(topics[1]),
                _topic_address(topics[2]),
            )
            expected = self._expected_proxy_admins.get(contract_key)
            unexpected = expected is not None and new_admin.lower() != expected
            findings.append(
                self._finding(
                    alert,
                    address=contract,
                    rule="unexpected_proxy_admin_change",
                    score=88 if unexpected else 30,
                    confidence=0.95 if expected is not None else 0.72,
                    classification="suspected_threat" if unexpected else "confirmed_event",
                    evidence=(
                        {
                            "event": "AdminChanged",
                            "proxy_contract": contract,
                            "previous_admin": previous_admin,
                            "new_admin": new_admin,
                            "expected_admin_configured": expected is not None,
                            "expected_admin": expected or "",
                        },
                    ),
                    recommendation=(
                        "Verify the proxy administrator change with the contract "
                        "owner and review the upgrade authority before interacting."
                    ),
                )
            )

        for candidate in self._alert_addresses(alert, topics):
            findings.extend(self._threat_intel_findings(alert, candidate))
        return tuple(findings)

    def observe_transaction(
        self, observation: TransactionObservation
    ) -> tuple[Finding, ...]:
        """Classify a transaction and bounded wallet activity window."""
        wallet = Web3.to_checksum_address(observation.wallet_address)
        wallet_key = f"{observation.network}:{wallet.lower()}"
        if wallet_key not in self._observations:
            if len(self._observations) >= MAX_TRACKED_WALLETS:
                oldest = next(iter(self._observations))
                del self._observations[oldest]
            self._observations[wallet_key] = deque(maxlen=MAX_OBSERVATIONS_PER_WALLET)

        findings: list[Finding] = []
        if observation.destination_address:
            findings.extend(
                self._transaction_threat_intel_findings(observation)
            )
        threshold_wei = int(
            self.monitor_config.large_transaction_threshold_eth * 10**18
        )
        if observation.value_wei >= threshold_wei:
            findings.append(
                self._transaction_finding(
                    observation,
                    rule="large_native_transaction",
                    score=75,
                    confidence=0.89,
                    evidence=(
                        {
                            "value_wei": observation.value_wei,
                            "destination": observation.destination_address or "",
                            "configured_threshold_wei": threshold_wei,
                        },
                    ),
                    recommendation=(
                        "Verify the transaction purpose and destination with the "
                        "wallet owner; monitoring does not initiate any response."
                    ),
                )
            )

        history = self._observations[wallet_key]
        if any(
            item.transaction_hash.lower() == observation.transaction_hash.lower()
            for item in history
        ):
            return ()
        cutoff = observation.observed_at - timedelta(
            seconds=self.config.abnormal_window_seconds
        )
        recent = [item for item in history if item.observed_at >= cutoff]
        recent.append(observation)
        if len(recent) >= self.config.abnormal_transaction_count:
            findings.append(
                self._transaction_finding(
                    observation,
                    rule="abnormal_transaction_frequency",
                    score=70,
                    confidence=0.82,
                    evidence=(
                        {
                            "transactions_in_window": len(recent),
                            "window_seconds": self.config.abnormal_window_seconds,
                            "outgoing_count": sum(item.outgoing for item in recent),
                        },
                    ),
                    recommendation=(
                        "Review the wallet's recent transactions and confirm the "
                        "activity with its owner; treat the pattern as a signal."
                    ),
                    evidence_status="derived_pattern",
                )
            )

        outgoing = [item for item in recent if item.outgoing]
        outgoing_total = sum(item.value_wei for item in outgoing)
        if (
            len(outgoing) >= self.config.wallet_drain_transaction_count
            and outgoing_total >= self.config.wallet_drain_threshold_wei
        ):
            findings.append(
                self._transaction_finding(
                    observation,
                    rule="potential_wallet_draining_activity",
                    score=95,
                    confidence=0.88,
                    evidence=(
                        {
                            "outgoing_transactions": len(outgoing),
                            "outgoing_value_wei": outgoing_total,
                            "window_seconds": self.config.abnormal_window_seconds,
                        },
                    ),
                    recommendation=(
                        "Contact the wallet owner through a trusted channel, "
                        "review transactions from a trusted explorer, and follow "
                        "the incident-response plan. Do not automate fund movement."
                    ),
                    evidence_status="derived_pattern",
                )
            )

        history.append(observation)
        return tuple(findings)

    def _finding(
        self,
        alert: Alert,
        *,
        address: str,
        rule: str,
        score: int,
        confidence: float,
        evidence: tuple[Mapping[str, str | int | bool], ...],
        recommendation: str,
        classification: str = "suspected_threat",
    ) -> Finding:
        return Finding(
            timestamp=self._timestamp(),
            network=alert.network,
            transaction_hash=alert.transaction_hash,
            address=address,
            detection_rule=rule,
            supporting_evidence=evidence
            + (
                {
                    "block_number": alert.block_number,
                    "block_hash": alert.block_hash,
                    "event_id": alert.event_id,
                },
            ),
            risk_score=score,
            confidence_level=confidence,
            recommended_action=recommendation,
            classification=classification,
            evidence_status=(
                "confirmed_blockchain_event"
                if alert.finality_status == "confirmation_depth_met"
                else "observed_blockchain_event"
            ),
        )

    def _transaction_finding(
        self,
        observation: TransactionObservation,
        *,
        rule: str,
        score: int,
        confidence: float,
        evidence: tuple[Mapping[str, str | int | bool], ...],
        recommendation: str,
        evidence_status: str | None = None,
    ) -> Finding:
        return Finding(
            timestamp=self._timestamp(),
            network=observation.network,
            transaction_hash=observation.transaction_hash,
            address=observation.wallet_address,
            detection_rule=rule,
            supporting_evidence=evidence,
            risk_score=score,
            confidence_level=confidence,
            recommended_action=recommendation,
            classification="suspected_threat",
            evidence_status=evidence_status
            or (
                "confirmed_blockchain_event"
                if observation.finality_status == "confirmation_depth_met"
                else "observed_blockchain_event"
            ),
        )

    def _alert_addresses(self, alert: Alert, topics: list[str]) -> set[str]:
        addresses = {str(alert.details.get("contract", "")).lower()}
        for topic in topics[1:]:
            try:
                addresses.add(_topic_address(topic).lower())
            except ValueError:
                continue
        return addresses - {""}

    def _threat_intel_findings(
        self, alert: Alert, address: str
    ) -> list[Finding]:
        indicators = self._indicators.get(address.lower(), ())
        return [
            self._finding(
                alert,
                address=address,
                rule="approved_threat_intelligence_match",
                score=100,
                confidence=0.99,
                evidence=(
                    {
                        "matched_address": address,
                        "source_id": indicator.source_id,
                        "source_evidence": indicator.evidence_reference,
                    },
                ),
                recommendation=(
                    "Do not interact further until a security reviewer validates "
                    "the source and assesses exposure."
                ),
            )
            for indicator in indicators
        ]

    def _transaction_threat_intel_findings(
        self, observation: TransactionObservation
    ) -> list[Finding]:
        destination = Web3.to_checksum_address(
            observation.destination_address or ""
        ).lower()
        indicators = self._indicators.get(destination, ())
        return [
            self._transaction_finding(
                observation,
                rule="approved_threat_intelligence_match",
                score=100,
                confidence=0.99,
                evidence=(
                    {
                        "matched_address": destination,
                        "source_id": indicator.source_id,
                        "source_evidence": indicator.evidence_reference,
                    },
                ),
                recommendation=(
                    "Do not interact further until a security reviewer validates "
                    "the source and assesses exposure."
                ),
            )
            for indicator in indicators
        ]

    def _timestamp(self) -> str:
        timestamp = self._clock()
        if timestamp.tzinfo is None:
            raise ValueError("Detection clock must return a timezone-aware datetime")
        return timestamp.astimezone(timezone.utc).isoformat()
