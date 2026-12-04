from __future__ import annotations

from typing import Any

import pytest

from monitoring.engine import (
    Alert,
    CHAIN_IDS,
    MonitorConfig,
    MonitorEngine,
    Network,
)

WALLET = "0x00000000000000000000000000000000000000a1"
TOKEN = "0x00000000000000000000000000000000000000b2"
TX_HASH = "0x" + "1" * 64
BLOCK_HASH = "0x" + "a" * 64
PARENT_HASH = "0x" + "b" * 64


def _topic_address(address: str) -> str:
    return "0x" + address[2:].lower().rjust(64, "0")


class FakeEth:
    def __init__(
        self,
        chain_id: int,
        blocks: dict[int, dict[str, Any]],
        logs: list[dict[str, Any]] | None = None,
    ) -> None:
        self.chain_id = chain_id
        self.blocks = blocks
        self.logs = logs or []
        self.block_number = max(blocks, default=0)
        self.fail_next_block_request = False

    def get_block(self, number: int, full_transactions: bool = False) -> dict[str, Any]:
        if self.fail_next_block_request:
            self.fail_next_block_request = False
            raise TimeoutError("mock temporary failure")
        return self.blocks[number]

    def get_logs(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        result = []
        for log in self.logs:
            if not query["fromBlock"] <= log["blockNumber"] <= query["toBlock"]:
                continue
            addresses = query.get("address")
            if addresses:
                address_set = addresses if isinstance(addresses, list) else [addresses]
                if log["address"].lower() not in {item.lower() for item in address_set}:
                    continue
            topic_filters = query.get("topics", [])
            matches = True
            for index, expected in enumerate(topic_filters):
                if expected is None:
                    continue
                actual = log["topics"][index].lower()
                candidates = expected if isinstance(expected, list) else [expected]
                if actual not in {item.lower() for item in candidates}:
                    matches = False
                    break
            if matches:
                result.append(log)
        return result


class FakeProvider:
    def __init__(self, eth: FakeEth) -> None:
        self.eth = eth


def _block(
    number: int,
    block_hash: str = BLOCK_HASH,
    transactions: list[dict[str, Any]] | None = None,
    parent_hash: str = PARENT_HASH,
) -> dict[str, Any]:
    return {
        "number": number,
        "hash": block_hash,
        "parentHash": parent_hash,
        "transactions": transactions or [],
    }


def _engine(
    eth: FakeEth,
    *,
    addresses: tuple[str, ...] = (WALLET,),
    contracts: tuple[str, ...] = (TOKEN,),
    **config_overrides: Any,
) -> MonitorEngine:
    config = MonitorConfig(
        rpc_urls={Network.BASE: "https://rpc.example.invalid"},
        monitored_addresses=addresses,
        monitored_contracts=contracts,
        requests_per_second=1000,
        **config_overrides,
    )
    return MonitorEngine(config, {Network.BASE: FakeProvider(eth)}, sleeper=lambda _: None)


def _transfer_log(block_hash: str = BLOCK_HASH, transaction_hash: str = TX_HASH) -> dict[str, Any]:
    transfer_topic = MonitorEngine._event_topics()["erc20_transfer"]
    return {
        "address": TOKEN,
        "topics": [
            transfer_topic,
            _topic_address(WALLET),
            _topic_address("0x00000000000000000000000000000000000000c3"),
        ],
        "data": "0x" + "0" * 64,
        "blockNumber": 7,
        "blockHash": block_hash,
        "transactionHash": transaction_hash,
        "logIndex": 0,
    }


def test_base_chain_id_is_verified_and_mismatch_rejected() -> None:
    assert CHAIN_IDS[Network.BASE] == 8453
    with pytest.raises(ValueError, match="chain ID mismatch"):
        _engine(FakeEth(1, {7: _block(7)}))


def test_configuration_validates_addresses_and_rpc_urls() -> None:
    with pytest.raises(ValueError, match="Invalid monitored address"):
        MonitorConfig(monitored_addresses=("not-an-address",))
    with pytest.raises(ValueError, match="http or https"):
        MonitorConfig(rpc_urls={Network.BASE: "file:///tmp/chain"})
    with pytest.raises(ValueError, match="user-info"):
        MonitorConfig(
            rpc_urls={Network.BASE: "https://user@rpc.example.invalid"}
        )


def test_alert_rejects_malformed_hashes() -> None:
    with pytest.raises(ValueError, match="32-byte hex strings"):
        Alert(
            event_id="event",
            event_type="erc20_transfer",
            network=Network.BASE.value,
            block_number=1,
            block_hash="bad",
            transaction_hash=TX_HASH,
            log_index=0,
            severity="medium",
            details={"contract": TOKEN},
        )


def test_config_from_env_supports_both_networks_and_wallets() -> None:
    config = MonitorConfig.from_env(
        {
            "BASE_RPC_URL": "https://base.example.invalid",
            "BASE_SEPOLIA_RPC_URL": "https://sepolia.example.invalid",
            "MONITORED_ADDRESSES": WALLET,
            "MONITORED_CONTRACTS": TOKEN,
            "LARGE_TRANSACTION_THRESHOLD_ETH": "2.5",
            "MONITOR_START_BLOCK": "123",
        }
    )
    assert set(config.rpc_urls) == {Network.BASE, Network.BASE_SEPOLIA}
    assert config.monitored_addresses == (WALLET,)
    assert config.monitored_contracts == (TOKEN,)
    assert config.large_transaction_threshold_eth == 2.5
    assert config.start_block == 123
    with pytest.raises(ValueError, match="Invalid numeric"):
        MonitorConfig.from_env({"RPC_MAX_RETRIES": "not-a-number"})


def test_transfer_logs_are_deduplicated() -> None:
    eth = FakeEth(8453, {7: _block(7)}, [_transfer_log()])
    engine = _engine(eth)
    first = engine.scan_block(Network.BASE, 7)
    second = engine.scan_block(Network.BASE, 7)
    assert len(first) == 1
    assert first[0].event_type == "erc20_transfer"
    assert second == ()
    assert len(engine.alerts) == 1


def test_erc721_token_approval_signature_is_not_parsed_as_erc20_allowance() -> None:
    approval_topic = MonitorEngine._event_topics()["erc20_approval"]
    nft_log = {
        "address": TOKEN,
        "topics": [
            approval_topic,
            _topic_address(WALLET),
            _topic_address("0x00000000000000000000000000000000000000c3"),
            "0x" + (99).to_bytes(32, "big").hex(),
        ],
        "data": "0x",
        "blockNumber": 7,
        "blockHash": BLOCK_HASH,
        "transactionHash": TX_HASH,
        "logIndex": 1,
    }
    findings = _engine(FakeEth(8453, {7: _block(7)}, [nft_log])).scan_block(
        Network.BASE, 7
    )
    assert len(findings) == 1
    assert findings[0].event_type == "nft_token_approval"


def test_reorganization_removes_orphaned_events_and_accepts_replacement() -> None:
    original = _transfer_log()
    eth = FakeEth(8453, {7: _block(7)}, [original])
    engine = _engine(eth)
    assert len(engine.scan_block(Network.BASE, 7)) == 1

    replacement_hash = "0x" + "c" * 64
    replacement_tx = "0x" + "2" * 64
    eth.blocks[7] = _block(7, block_hash=replacement_hash)
    eth.logs = [_transfer_log(replacement_hash, replacement_tx)]
    replacement = engine.scan_block(Network.BASE, 7)

    assert len(replacement) == 1
    assert replacement[0].block_hash == replacement_hash
    assert {alert.block_hash for alert in engine.alerts} == {replacement_hash}


def test_large_native_transaction_alert_uses_threshold_and_wallet_scope() -> None:
    tx = {
        "hash": TX_HASH,
        "from": WALLET,
        "to": TOKEN,
        "value": 2 * 10**18,
    }
    eth = FakeEth(8453, {7: _block(7, transactions=[tx])})
    engine = _engine(eth, large_transaction_threshold_eth="1")
    findings = engine.scan_block(Network.BASE, 7)
    assert len(findings) == 1
    assert findings[0].event_type == "large_native_transaction"
    assert findings[0].details["value_wei"] == 2 * 10**18


def test_retry_recovers_from_transient_rpc_error() -> None:
    eth = FakeEth(8453, {7: _block(7)})
    eth.fail_next_block_request = True
    engine = _engine(eth, max_retries=1)
    assert engine.scan_block(Network.BASE, 7) == ()


def test_scan_latest_obeys_confirmation_and_start_block() -> None:
    blocks = {8: _block(8), 9: _block(9), 10: _block(10)}
    eth = FakeEth(8453, blocks)
    engine = _engine(eth, start_block=8, confirmation_depth=2)
    engine.scan_latest(Network.BASE)
    assert set(engine._canonical_hashes[Network.BASE]) == {8}


def test_scan_latest_returns_replacement_alert_after_reorganization() -> None:
    eth = FakeEth(8453, {7: _block(7)}, [_transfer_log()])
    eth.block_number = 9
    engine = _engine(eth, confirmation_depth=2)
    original = engine.scan_latest(Network.BASE)
    assert len(original) == 1
    assert original[0].finality_status == "confirmation_depth_met"

    replacement_hash = "0x" + "c" * 64
    eth.blocks[7] = _block(7, block_hash=replacement_hash)
    eth.logs = [_transfer_log(replacement_hash, "0x" + "2" * 64)]
    replacement = engine.scan_latest(Network.BASE)

    assert len(replacement) == 1
    assert replacement[0].block_hash == replacement_hash
    assert replacement[0].finality_status == "confirmation_depth_met"
