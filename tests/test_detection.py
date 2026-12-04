from datetime import datetime, timedelta, timezone

from detection.engine import (
    DetectionConfig,
    ThreatDetectionEngine,
    ThreatIntelIndicator,
    TransactionObservation,
    UINT256_MAX,
)
from monitoring.engine import Alert, MonitorConfig, Network, MonitorEngine

WALLET = "0x00000000000000000000000000000000000000a1"
SPENDER = "0x00000000000000000000000000000000000000b2"
CONTRACT = "0x00000000000000000000000000000000000000c3"
IMPLEMENTATION = "0x00000000000000000000000000000000000000d4"
TX_HASH = "0x" + "1" * 64
BLOCK_HASH = "0x" + "a" * 64


def _topic(address: str) -> str:
    return "0x" + address[2:].lower().rjust(64, "0")


def _alert(event_type: str, topics: list[str], data: str = "0x" + "0" * 64) -> Alert:
    return Alert(
        event_id=f"{event_type}:{TX_HASH}:0",
        event_type=event_type,
        network=Network.BASE.value,
        block_number=123,
        block_hash=BLOCK_HASH,
        transaction_hash=TX_HASH,
        log_index=0,
        severity="medium",
        details={"contract": CONTRACT, "topics": ",".join(topics), "data": data},
    )


def _engine(config: DetectionConfig | None = None) -> ThreatDetectionEngine:
    return ThreatDetectionEngine(MonitorConfig(), config)


def test_unlimited_approval_is_suspected_with_evidence_and_action() -> None:
    approval = MonitorEngine._event_topics()["erc20_approval"]
    alert = _alert(
        "erc20_approval",
        [approval, _topic(WALLET), _topic(SPENDER)],
        "0x" + UINT256_MAX.to_bytes(32, "big").hex(),
    )
    finding = _engine().analyze_alert(alert)[0]
    assert finding.detection_rule == "unlimited_token_approval"
    assert finding.risk_score == 90
    assert finding.classification == "suspected_threat"
    assert finding.evidence_status == "observed_blockchain_event"
    assert finding.supporting_evidence[0]["amount"] == str(UINT256_MAX)
    assert "manually" in finding.recommended_action


def test_zero_token_approval_does_not_flag_a_new_spender() -> None:
    event_topic = MonitorEngine._event_topics()["erc20_approval"]
    config = DetectionConfig(
        allowed_spenders={WALLET: frozenset({IMPLEMENTATION})}
    )
    revoked = _alert(
        "erc20_approval",
        [event_topic, _topic(WALLET), _topic(SPENDER)],
        "0x" + "0" * 64,
    )
    positive = _alert(
        "erc20_approval",
        [event_topic, _topic(WALLET), _topic(SPENDER)],
        "0x" + (1).to_bytes(32, "big").hex(),
    )
    engine = _engine(config)
    assert not any(
        finding.detection_rule == "unexpected_token_spender"
        for finding in engine.analyze_alert(revoked)
    )
    assert any(
        finding.detection_rule == "unexpected_token_spender"
        for finding in engine.analyze_alert(positive)
    )


def test_unexpected_nft_operator_is_reported() -> None:
    event_topic = MonitorEngine._event_topics()["nft_operator_approval"]
    config = DetectionConfig(allowed_operators={WALLET: frozenset({IMPLEMENTATION})})
    alert = _alert(
        "nft_operator_approval",
        [event_topic, _topic(WALLET), _topic(SPENDER)],
        "0x" + (1).to_bytes(32, "big").hex(),
    )
    findings = _engine(config).analyze_alert(alert)
    assert findings[0].detection_rule == "unexpected_wallet_permission"
    assert findings[0].classification == "suspected_threat"


def test_unexpected_nft_token_approval_is_reported() -> None:
    event_topic = MonitorEngine._event_topics()["erc20_approval"]
    alert = _alert(
        "nft_token_approval",
        [
            event_topic,
            _topic(WALLET),
            _topic(SPENDER),
            "0x" + (99).to_bytes(32, "big").hex(),
        ],
        "0x",
    )
    findings = _engine(
        DetectionConfig(allowed_operators={WALLET: frozenset({IMPLEMENTATION})})
    ).analyze_alert(alert)
    assert findings[0].detection_rule == "unexpected_wallet_permission"
    assert findings[0].supporting_evidence[0]["token_id"] == 99


def test_unexpected_ownership_and_proxy_changes_are_suspected() -> None:
    ownership = _alert(
        "ownership_change",
        [
            MonitorEngine._event_topics()["ownership_change"],
            _topic(WALLET),
            _topic(SPENDER),
        ],
    )
    upgrade = _alert(
        "proxy_upgrade",
        [
            MonitorEngine._event_topics()["proxy_upgrade"],
            _topic(SPENDER),
        ],
    )
    config = DetectionConfig(
        expected_owners={CONTRACT: WALLET},
        expected_implementations={CONTRACT: IMPLEMENTATION},
        expected_proxy_admins={CONTRACT: WALLET},
    )
    admin_change = _alert(
        "proxy_admin_change",
        [
            MonitorEngine._event_topics()["proxy_admin_change"],
            _topic(WALLET),
            _topic(SPENDER),
        ],
    )
    findings = (
        _engine(config).analyze_alert(ownership)
        + _engine(config).analyze_alert(upgrade)
        + _engine(config).analyze_alert(admin_change)
    )
    assert [finding.detection_rule for finding in findings] == [
        "suspicious_contract_ownership_change",
        "unexpected_proxy_implementation_upgrade",
        "unexpected_proxy_admin_change",
    ]
    assert all(finding.classification == "suspected_threat" for finding in findings)


def test_threat_intelligence_requires_explicitly_approved_source() -> None:
    approval = MonitorEngine._event_topics()["erc20_approval"]
    alert = _alert(
        "erc20_approval",
        [approval, _topic(WALLET), _topic(SPENDER)],
        "0x" + (1).to_bytes(32, "big").hex(),
    )
    indicator = ThreatIntelIndicator(SPENDER, "feed-x", "indicator-123")
    unapproved = _engine(
        DetectionConfig(threat_indicators=(indicator,))
    ).analyze_alert(alert)
    approved = _engine(
        DetectionConfig(
            approved_threat_sources=frozenset({"feed-x"}),
            threat_indicators=(indicator,),
        )
    ).analyze_alert(alert)
    assert not any(
        finding.detection_rule == "approved_threat_intelligence_match"
        for finding in unapproved
    )
    matched = [
        finding
        for finding in approved
        if finding.detection_rule == "approved_threat_intelligence_match"
    ]
    assert len(matched) == 1
    assert matched[0].risk_score == 100


def test_abnormal_pattern_and_potential_draining_are_flagged() -> None:
    config = DetectionConfig(
        abnormal_transaction_count=3,
        wallet_drain_transaction_count=2,
        wallet_drain_threshold_wei=2 * 10**18,
    )
    engine = _engine(config)
    now = datetime.now(timezone.utc)
    results = []
    for index in range(3):
        tx_hash = "0x" + format(index + 1, "064x")
        observation = TransactionObservation(
            network=Network.BASE.value,
            transaction_hash=tx_hash,
            wallet_address=WALLET,
            destination_address=SPENDER,
            value_wei=10**18,
            observed_at=now + timedelta(seconds=index),
            outgoing=True,
        )
        results.append(engine.observe_transaction(observation))
    rules = {finding.detection_rule for item in results for finding in item}
    assert "potential_wallet_draining_activity" in rules
    assert "abnormal_transaction_frequency" in rules
    assert all(0 <= finding.risk_score <= 100 for item in results for finding in item)
    assert engine.observe_transaction(observation) == ()


def test_large_transaction_finding_uses_observation_finality() -> None:
    engine = _engine(DetectionConfig())
    observation = TransactionObservation(
        network=Network.BASE.value,
        transaction_hash="0x" + "2" * 64,
        wallet_address=WALLET,
        destination_address=SPENDER,
        value_wei=11 * 10**18,
        observed_at=datetime.now(timezone.utc),
        outgoing=True,
        finality_status="confirmation_depth_met",
    )
    findings = engine.observe_transaction(observation)
    assert findings[0].detection_rule == "large_native_transaction"
    assert findings[0].evidence_status == "confirmed_blockchain_event"


def test_transaction_patterns_are_isolated_by_network() -> None:
    engine = _engine(DetectionConfig(abnormal_transaction_count=2))
    now = datetime.now(timezone.utc)
    findings = []
    for index, network in enumerate((Network.BASE, Network.BASE_SEPOLIA), start=1):
        findings.extend(
            engine.observe_transaction(
                TransactionObservation(
                    network=network.value,
                    transaction_hash="0x" + format(index, "064x"),
                    wallet_address=WALLET,
                    destination_address=SPENDER,
                    value_wei=0,
                    observed_at=now + timedelta(seconds=index),
                    outgoing=True,
                )
            )
        )
    assert not any(
        finding.detection_rule == "abnormal_transaction_frequency"
        for finding in findings
    )


def test_input_validation_rejects_bad_addresses_and_hashes() -> None:
    try:
        TransactionObservation(
            network=Network.BASE.value,
            transaction_hash="bad",
            wallet_address=WALLET,
            destination_address=SPENDER,
            value_wei=0,
            observed_at=datetime.now(timezone.utc),
            outgoing=True,
        )
    except ValueError as exc:
        assert "transaction_hash" in str(exc)
    else:
        raise AssertionError("invalid transaction hash should be rejected")
