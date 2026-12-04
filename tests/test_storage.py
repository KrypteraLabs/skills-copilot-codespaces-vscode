from typing import Any

from monitoring.engine import MonitorConfig, MonitorEngine, Network
from storage.sqlite_store import SQLiteStateStore

WALLET = "0x00000000000000000000000000000000000000a1"
TOKEN = "0x00000000000000000000000000000000000000b2"
TX_HASH = "0x" + "1" * 64
BLOCK_HASH = "0x" + "a" * 64


class FakeEth:
    def __init__(
        self, blocks: dict[int, dict[str, Any]], logs: list[dict[str, Any]]
    ) -> None:
        self.chain_id = 8453
        self.blocks = blocks
        self.logs = logs

    def get_block(self, number: int, full_transactions: bool = False) -> dict[str, Any]:
        return self.blocks[number]

    def get_logs(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            log
            for log in self.logs
            if log["blockNumber"] == query["fromBlock"]
            and query["topics"][0] == log["topics"][0]
            and (
                not query.get("address")
                or log["address"].lower() in {
                    address.lower()
                    for address in (
                        query["address"]
                        if isinstance(query["address"], list)
                        else [query["address"]]
                    )
                }
            )
        ]


class FakeProvider:
    def __init__(self, eth: FakeEth) -> None:
        self.eth = eth


def _block(number: int, block_hash: str = BLOCK_HASH) -> dict[str, Any]:
    return {
        "number": number,
        "hash": block_hash,
        "parentHash": "0x" + "b" * 64,
        "transactions": [],
    }


def _transfer_log(block_hash: str, tx_hash: str) -> dict[str, Any]:
    transfer = MonitorEngine._event_topics()["erc20_transfer"]
    return {
        "address": TOKEN,
        "topics": [
            transfer,
            "0x" + WALLET[2:].rjust(64, "0"),
            "0x" + ("0" * 39 + "c"),
        ],
        "data": "0x" + "0" * 64,
        "blockNumber": 7,
        "blockHash": block_hash,
        "transactionHash": tx_hash,
        "logIndex": 0,
    }


def _engine(eth: FakeEth, store: SQLiteStateStore) -> MonitorEngine:
    config = MonitorConfig(
        rpc_urls={Network.BASE: "https://rpc.example.invalid"},
        monitored_addresses=(WALLET,),
        monitored_contracts=(TOKEN,),
        requests_per_second=1000,
    )
    return MonitorEngine(
        config,
        {Network.BASE: FakeProvider(eth)},
        state_store=store,
        sleeper=lambda _: None,
    )


def test_sqlite_store_restores_dedup_state_across_engine_restart(tmp_path) -> None:
    database = tmp_path / "sentinel.sqlite3"
    eth = FakeEth({7: _block(7)}, [_transfer_log(BLOCK_HASH, TX_HASH)])
    store = SQLiteStateStore(database)
    first_engine = _engine(eth, store)
    assert len(first_engine.scan_block(Network.BASE, 7)) == 1
    store.close()

    reopened_store = SQLiteStateStore(database)
    restarted_engine = _engine(eth, reopened_store)
    assert restarted_engine.scan_block(Network.BASE, 7) == ()
    assert len(restarted_engine.alerts) == 1
    assert restarted_engine.alerts[0].block_hash == BLOCK_HASH
    reopened_store.close()


def test_sqlite_store_reorg_removes_orphaned_alerts(tmp_path) -> None:
    database = tmp_path / "sentinel.sqlite3"
    eth = FakeEth({7: _block(7)}, [_transfer_log(BLOCK_HASH, TX_HASH)])
    store = SQLiteStateStore(database)
    engine = _engine(eth, store)
    engine.scan_block(Network.BASE, 7)

    replacement_hash = "0x" + "c" * 64
    replacement_tx = "0x" + "2" * 64
    eth.blocks[7] = _block(7, block_hash=replacement_hash)
    eth.logs = [_transfer_log(replacement_hash, replacement_tx)]
    replacement = engine.scan_block(Network.BASE, 7)

    assert len(replacement) == 1
    assert {alert.block_hash for alert in engine.alerts} == {replacement_hash}
    assert len(store.load_alerts(Network.BASE.value)) == 1
    store.close()


def test_sqlite_store_rejects_uri_database_names() -> None:
    try:
        SQLiteStateStore("file:sentinel?mode=memory")
    except ValueError as exc:
        assert "URI paths are disabled" in str(exc)
    else:
        raise AssertionError("SQLite URI path should be rejected")
