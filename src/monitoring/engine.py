"""Read-only, reorganization-aware Base chain monitoring."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field, replace
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Callable, Mapping
from urllib.parse import urlsplit

from web3 import Web3

logger = logging.getLogger(__name__)
WEI_PER_ETH = Decimal(10**18)
MAX_MONITORED_ADDRESSES = 500
MAX_REQUESTS_PER_SECOND = Decimal("1000")
MAX_RPC_RETRIES = 10
MAX_RETRY_BACKOFF_SECONDS = Decimal("60")
MAX_CONFIRMATION_DEPTH = 100_000


class Network(str, Enum):
    BASE = "base"
    BASE_SEPOLIA = "base-sepolia"


CHAIN_IDS = {
    Network.BASE: 8453,
    Network.BASE_SEPOLIA: 84532,
}

EVENT_SIGNATURES = {
    "erc20_transfer": "Transfer(address,address,uint256)",
    "erc20_approval": "Approval(address,address,uint256)",
    "nft_operator_approval": "ApprovalForAll(address,address,bool)",
    "ownership_change": "OwnershipTransferred(address,address)",
    "proxy_upgrade": "Upgraded(address)",
    "beacon_upgrade": "BeaconUpgraded(address)",
    "proxy_admin_change": "AdminChanged(address,address)",
}


def _positive_decimal(name: str, value: Decimal | str | int) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a positive number")
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a positive number") from exc
    if not parsed.is_finite() or parsed <= 0:
        raise ValueError(f"{name} must be a positive number")
    return parsed


def _validate_rpc_url(value: str) -> str:
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError("RPC URL must be a string of at most 4096 characters")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("RPC URLs must be absolute http or https URLs")
    if parsed.username or parsed.password:
        raise ValueError("RPC URL user-info credentials are not allowed")
    return value


@dataclass(frozen=True)
class MonitorConfig:
    """Validated, non-secret configuration for read-only monitoring."""

    rpc_urls: Mapping[Network, str] = field(default_factory=dict)
    monitored_addresses: tuple[str, ...] = ()
    monitored_contracts: tuple[str, ...] = ()
    large_transaction_threshold_eth: Decimal = Decimal("10")
    requests_per_second: Decimal = Decimal("5")
    max_retries: int = 3
    retry_backoff_seconds: Decimal = Decimal("0.25")
    confirmation_depth: int = 2
    start_block: int | None = None

    def __post_init__(self) -> None:
        normalized_urls: dict[Network, str] = {}
        for network_value, url in self.rpc_urls.items():
            try:
                network = Network(network_value)
            except ValueError as exc:
                raise ValueError(f"Unsupported network: {network_value}") from exc
            normalized_urls[network] = _validate_rpc_url(url)
        object.__setattr__(self, "rpc_urls", normalized_urls)

        if (
            len(self.monitored_addresses) + len(self.monitored_contracts)
            > MAX_MONITORED_ADDRESSES
        ):
            raise ValueError(
                f"At most {MAX_MONITORED_ADDRESSES} addresses may be monitored"
            )
        for field_name in ("monitored_addresses", "monitored_contracts"):
            normalized: list[str] = []
            seen: set[str] = set()
            for address in getattr(self, field_name):
                if not isinstance(address, str) or not Web3.is_address(address):
                    raise ValueError(f"Invalid monitored address: {address!r}")
                checksum_address = Web3.to_checksum_address(address)
                if checksum_address.lower() not in seen:
                    normalized.append(checksum_address)
                    seen.add(checksum_address.lower())
            object.__setattr__(self, field_name, tuple(normalized))

        object.__setattr__(
            self,
            "large_transaction_threshold_eth",
            _positive_decimal(
                "large_transaction_threshold_eth",
                self.large_transaction_threshold_eth,
            ),
        )
        if (
            self.large_transaction_threshold_eth * WEI_PER_ETH
        ) != (self.large_transaction_threshold_eth * WEI_PER_ETH).to_integral_value():
            raise ValueError(
                "large_transaction_threshold_eth must have at most 18 decimal places"
            )
        object.__setattr__(
            self,
            "requests_per_second",
            _positive_decimal("requests_per_second", self.requests_per_second),
        )
        if self.requests_per_second > MAX_REQUESTS_PER_SECOND:
            raise ValueError(
                f"requests_per_second must not exceed {MAX_REQUESTS_PER_SECOND}"
            )
        try:
            if isinstance(self.retry_backoff_seconds, bool):
                raise ValueError
            backoff = Decimal(str(self.retry_backoff_seconds))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("retry_backoff_seconds must be zero or greater") from exc
        if not backoff.is_finite() or backoff < 0:
            raise ValueError("retry_backoff_seconds must be zero or greater")
        if backoff > MAX_RETRY_BACKOFF_SECONDS:
            raise ValueError(
                f"retry_backoff_seconds must not exceed {MAX_RETRY_BACKOFF_SECONDS}"
            )
        object.__setattr__(self, "retry_backoff_seconds", backoff)
        if (
            isinstance(self.max_retries, bool)
            or not isinstance(self.max_retries, int)
            or self.max_retries < 0
        ):
            raise ValueError("max_retries must be zero or greater")
        if self.max_retries > MAX_RPC_RETRIES:
            raise ValueError(f"max_retries must not exceed {MAX_RPC_RETRIES}")
        if (
            isinstance(self.confirmation_depth, bool)
            or not isinstance(self.confirmation_depth, int)
            or self.confirmation_depth < 0
        ):
            raise ValueError("confirmation_depth must be zero or greater")
        if self.confirmation_depth > MAX_CONFIRMATION_DEPTH:
            raise ValueError(
                f"confirmation_depth must not exceed {MAX_CONFIRMATION_DEPTH}"
            )
        if self.start_block is not None and (
            isinstance(self.start_block, bool)
            or not isinstance(self.start_block, int)
            or self.start_block < 0
        ):
            raise ValueError("start_block must be zero or greater")

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> MonitorConfig:
        """Create configuration from environment variables, without connecting."""
        values = os.environ if environ is None else environ
        rpc_urls: dict[Network, str] = {}
        for network, variable in (
            (Network.BASE, "BASE_RPC_URL"),
            (Network.BASE_SEPOLIA, "BASE_SEPOLIA_RPC_URL"),
        ):
            endpoint = values.get(variable, "").strip()
            if endpoint:
                rpc_urls[network] = endpoint

        addresses = tuple(
            item.strip()
            for item in values.get("MONITORED_ADDRESSES", "").split(",")
            if item.strip()
        )
        contracts = tuple(
            item.strip()
            for item in values.get("MONITORED_CONTRACTS", "").split(",")
            if item.strip()
        )
        try:
            threshold = Decimal(values.get("LARGE_TRANSACTION_THRESHOLD_ETH", "10"))
            request_rate = Decimal(values.get("RPC_REQUESTS_PER_SECOND", "5"))
            retries = int(values.get("RPC_MAX_RETRIES", "3"))
            backoff = Decimal(values.get("RPC_RETRY_BACKOFF_SECONDS", "0.25"))
            confirmations = int(values.get("CONFIRMATION_DEPTH", "2"))
            start_block_text = values.get("MONITOR_START_BLOCK", "").strip()
            start_block = int(start_block_text) if start_block_text else None
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("Invalid numeric monitoring configuration") from exc
        return cls(
            rpc_urls=rpc_urls,
            monitored_addresses=addresses,
            monitored_contracts=contracts,
            large_transaction_threshold_eth=threshold,
            requests_per_second=request_rate,
            max_retries=retries,
            retry_backoff_seconds=backoff,
            confirmation_depth=confirmations,
            start_block=start_block,
        )


@dataclass(frozen=True)
class Alert:
    """One evidence-linked monitoring finding."""

    event_id: str
    event_type: str
    network: str
    block_number: int
    block_hash: str
    transaction_hash: str
    log_index: int | None
    severity: str
    details: Mapping[str, str | int]
    finality_status: str = "observed"

    def __post_init__(self) -> None:
        try:
            Network(self.network)
        except ValueError as exc:
            raise ValueError(f"Unsupported network: {self.network}") from exc
        if not isinstance(self.details, Mapping):
            raise ValueError("Alert details must be a mapping")
        if (
            isinstance(self.block_number, bool)
            or not isinstance(self.block_number, int)
            or self.block_number < 0
        ):
            raise ValueError("block_number must be zero or greater")
        if not _is_hash(self.block_hash) or not _is_hash(self.transaction_hash):
            raise ValueError("block and transaction hashes must be 32-byte hex strings")
        if self.log_index is not None and (
            isinstance(self.log_index, bool)
            or not isinstance(self.log_index, int)
            or self.log_index < 0
        ):
            raise ValueError("log_index must be zero or greater")
        if self.finality_status not in {"observed", "confirmation_depth_met"}:
            raise ValueError("Unsupported finality status")
        contract = self.details.get("contract")
        if contract and (
            not isinstance(contract, str) or not Web3.is_address(contract)
        ):
            raise ValueError("Alert contract address is invalid")


def _is_hash(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 66 or not value.startswith("0x"):
        return False
    try:
        int(value[2:], 16)
    except ValueError:
        return False
    return True


class _RateLimiter:
    def __init__(
        self,
        requests_per_second: Decimal,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self._interval = 1.0 / float(requests_per_second)
        self._clock = clock
        self._sleeper = sleeper
        self._last_request: float | None = None
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = self._clock()
            if self._last_request is not None:
                delay = self._interval - (now - self._last_request)
                if delay > 0:
                    self._sleeper(delay)
            self._last_request = self._clock()


class JsonLogFormatter(logging.Formatter):
    """Emit predictable JSON log records without RPC URLs or wallet addresses."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("network", "operation", "attempt", "block_number", "event_type"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        return json.dumps(payload, sort_keys=True)


def configure_json_logging(level: int = logging.INFO) -> None:
    """Configure application logging in structured JSON format."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


class MonitorEngine:
    """Poll configured chains using only read methods of Web3.py."""

    def __init__(
        self,
        config: MonitorConfig,
        providers: Mapping[Network | str, Any],
        *,
        state_store: Any | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.config = config
        self._providers: dict[Network, Any] = {}
        self._limiter = _RateLimiter(config.requests_per_second, clock, sleeper)
        self._sleeper = sleeper
        self._state_store = state_store
        self._canonical_hashes: dict[Network, dict[int, str]] = {}
        self._alerts: dict[Network, dict[str, Alert]] = {}

        for network_value, provider in providers.items():
            try:
                network = Network(network_value)
            except ValueError as exc:
                raise ValueError(f"Unsupported provider network: {network_value}") from exc
            if network not in config.rpc_urls:
                raise ValueError(f"No RPC URL configured for {network.value}")
            self._providers[network] = provider

            actual_chain_id = int(
                self._rpc(
                    network,
                    "get_chain_id",
                    lambda: provider.eth.chain_id,
                )
            )
            expected_chain_id = CHAIN_IDS[network]
            if actual_chain_id != expected_chain_id:
                raise ValueError(
                    f"RPC chain ID mismatch for {network.value}: "
                    f"expected {expected_chain_id}, got {actual_chain_id}"
                )
            self._canonical_hashes[network] = (
                state_store.load_block_hashes(network.value) if state_store else {}
            )
            stored_alerts = state_store.load_alerts(network.value) if state_store else ()
            self._alerts[network] = {
                alert.event_id: alert for alert in stored_alerts
            }
            logger.info(
                "rpc_chain_verified",
                extra={"network": network.value, "operation": "verify_chain"},
            )

    @classmethod
    def from_configured_rpc(cls, config: MonitorConfig) -> MonitorEngine:
        """Explicitly create HTTP providers for configured RPC URLs."""
        providers = {
            network: Web3(
                Web3.HTTPProvider(url, request_kwargs={"timeout": 15})
            )
            for network, url in config.rpc_urls.items()
        }
        return cls(config, providers)

    @property
    def alerts(self) -> tuple[Alert, ...]:
        """Return the current canonical alert set."""
        return tuple(
            alert
            for network_alerts in self._alerts.values()
            for alert in network_alerts.values()
        )

    def scan_latest(self, network: Network | str) -> tuple[Alert, ...]:
        """Scan through the latest block outside the configured confirmation depth."""
        selected_network = self._network(network)
        provider = self._provider(selected_network)
        latest = self._rpc(
            selected_network,
            "get_block_number",
            lambda: provider.eth.block_number,
        )
        target_block = int(latest) - self.config.confirmation_depth
        if target_block < 0:
            if self._canonical_hashes[selected_network]:
                self._rollback_from(selected_network, 0)
            return ()
        canonical = self._canonical_hashes[selected_network]
        fresh: list[Alert] = []
        if canonical:
            last_block = max(canonical)
            if last_block <= target_block:
                # Re-read the last known block below to detect a reorganization
                # before scanning forward; event IDs make this safe to repeat.
                start_block = last_block + 1
            else:
                self._rollback_from(selected_network, target_block + 1)
                start_block = target_block
        else:
            start_block = (
                self.config.start_block
                if self.config.start_block is not None
                else target_block
            )

        if canonical and max(canonical) <= target_block:
            last_block = max(canonical)
            fresh.extend(self.scan_block(selected_network, last_block))
            start_block = last_block + 1
        for block_number in range(start_block, target_block + 1):
            fresh.extend(self.scan_block(selected_network, block_number))
        alerts = self._alerts[selected_network]
        for event_id, alert in tuple(alerts.items()):
            if (
                alert.block_number <= target_block
                and alert.finality_status == "observed"
            ):
                alerts[event_id] = replace(
                    alert, finality_status="confirmation_depth_met"
                )
                if self._state_store:
                    self._state_store.save_alert(alerts[event_id])
        return tuple(alerts.get(alert.event_id, alert) for alert in fresh)

    def scan_block(self, network: Network | str, block_number: int) -> tuple[Alert, ...]:
        """Scan one block and return only newly discovered alerts."""
        selected_network = self._network(network)
        if isinstance(block_number, bool) or not isinstance(block_number, int):
            raise ValueError("block_number must be an integer")
        if block_number < 0:
            raise ValueError("block_number must be zero or greater")
        provider = self._provider(selected_network)
        block = self._rpc(
            selected_network,
            "get_block",
            lambda: provider.eth.get_block(block_number, full_transactions=True),
        )
        actual_number = int(block["number"])
        if actual_number != block_number:
            raise ValueError("RPC returned a different block number than requested")
        block_hash = self._hex(block["hash"])
        parent_hash = self._hex(block["parentHash"])
        if not _is_hash(block_hash) or not _is_hash(parent_hash):
            raise ValueError("RPC returned an invalid block hash")
        canonical = self._canonical_hashes[selected_network]
        fresh_alerts: list[Alert] = []
        if (
            block_number in canonical
            and canonical[block_number] != block_hash
        ):
            self._rollback_from(selected_network, block_number)
        if (
            block_number > 0
            and block_number - 1 in canonical
            and canonical[block_number - 1] != parent_hash
        ):
            self._rollback_from(selected_network, block_number - 1)
            fresh_alerts.extend(
                self.scan_block(selected_network, block_number - 1)
            )

        canonical[block_number] = block_hash
        if self._state_store:
            self._state_store.save_block(
                selected_network.value, block_number, block_hash
            )
        for transaction in block.get("transactions", ()):
            alert = self._large_transaction_alert(
                selected_network, block_number, block_hash, transaction
            )
            if alert and alert.event_id not in self._alerts[selected_network]:
                self._alerts[selected_network][alert.event_id] = alert
                if self._state_store:
                    self._state_store.save_alert(alert)
                fresh_alerts.append(alert)

        for event_type, topic in self._event_topics().items():
            for log_filter in self._filters(event_type, topic):
                logs = self._rpc(
                    selected_network,
                    "get_logs",
                    lambda log_filter=log_filter: provider.eth.get_logs(
                        {
                            **log_filter,
                            "fromBlock": block_number,
                            "toBlock": block_number,
                        }
                    ),
                )
                for log in logs:
                    alert = self._log_alert(selected_network, event_type, log)
                    if alert.event_id not in self._alerts[selected_network]:
                        self._alerts[selected_network][alert.event_id] = alert
                        if self._state_store:
                            self._state_store.save_alert(alert)
                        fresh_alerts.append(alert)

        logger.info(
            "block_scanned",
            extra={"network": selected_network.value, "block_number": block_number},
        )
        return tuple(fresh_alerts)

    def _network(self, network: Network | str) -> Network:
        try:
            return Network(network)
        except ValueError as exc:
            raise ValueError(f"Unsupported network: {network}") from exc

    def _provider(self, network: Network) -> Any:
        try:
            return self._providers[network]
        except KeyError as exc:
            raise ValueError(f"No provider configured for {network.value}") from exc

    def _rpc(self, network: Network, operation: str, call: Callable[[], Any]) -> Any:
        for attempt in range(self.config.max_retries + 1):
            self._limiter.acquire()
            try:
                return call()
            except Exception:
                if attempt >= self.config.max_retries:
                    logger.error(
                        "rpc_request_failed",
                        extra={
                            "network": network.value,
                            "operation": operation,
                            "attempt": attempt + 1,
                        },
                    )
                    raise
                logger.warning(
                    "rpc_request_retry",
                    extra={
                        "network": network.value,
                        "operation": operation,
                        "attempt": attempt + 1,
                    },
                )
                delay = float(self.config.retry_backoff_seconds) * (2**attempt)
                if delay:
                    self._sleeper(delay)
        raise RuntimeError("RPC retry loop ended unexpectedly")

    @staticmethod
    def _event_topics() -> dict[str, str]:
        return {
            event_type: MonitorEngine._hex(Web3.keccak(text=signature))
            for event_type, signature in EVENT_SIGNATURES.items()
        }

    def _filters(self, event_type: str, topic: str) -> tuple[dict[str, Any], ...]:
        if event_type in {"erc20_transfer", "erc20_approval", "nft_operator_approval"}:
            watched = self.config.monitored_addresses
            if not watched:
                return ()
            watched_topics = [self._address_topic(address) for address in watched]
            return (
                {"topics": [topic, watched_topics, None]},
                {"topics": [topic, None, watched_topics]},
            )
        if not self.config.monitored_contracts:
            return ()
        return (
            {"address": list(self.config.monitored_contracts), "topics": [topic]},
        )

    def _large_transaction_alert(
        self,
        network: Network,
        block_number: int,
        block_hash: str,
        transaction: Mapping[str, Any],
    ) -> Alert | None:
        watched = {address.lower() for address in self.config.monitored_addresses}
        sender = str(transaction.get("from", "")).lower()
        recipient_value = transaction.get("to")
        recipient = str(recipient_value).lower() if recipient_value else ""
        if not watched.intersection({sender, recipient}):
            return None
        value_wei = int(transaction.get("value", 0))
        value_eth = Decimal(value_wei) / WEI_PER_ETH
        if value_eth < self.config.large_transaction_threshold_eth:
            return None
        tx_hash = self._hex(transaction["hash"])
        return Alert(
            event_id=f"{network.value}:{block_hash}:{tx_hash}:native",
            event_type="large_native_transaction",
            network=network.value,
            block_number=block_number,
            block_hash=block_hash,
            transaction_hash=tx_hash,
            log_index=None,
            severity="high",
            details={
                "value_wei": value_wei,
                "value_eth": str(value_eth),
            },
        )

    def _log_alert(
        self, network: Network, event_type: str, log: Mapping[str, Any]
    ) -> Alert:
        block_number = int(log["blockNumber"])
        block_hash = self._hex(log["blockHash"])
        tx_hash = self._hex(log["transactionHash"])
        log_index = int(log["logIndex"])
        topics = log.get("topics", ())
        data = self._hex(log.get("data", "0x"))
        if (
            event_type == "erc20_approval"
            and len(topics) >= 4
            and data == "0x"
        ):
            # ERC-721 Approval shares ERC-20's signature but indexes tokenId
            # and leaves data empty; do not decode it as an allowance amount.
            event_type = "nft_token_approval"
        event_id = f"{network.value}:{block_hash}:{tx_hash}:{log_index}"
        return Alert(
            event_id=event_id,
            event_type=event_type,
            network=network.value,
            block_number=block_number,
            block_hash=block_hash,
            transaction_hash=tx_hash,
            log_index=log_index,
            severity="medium",
            details={
                "contract": str(log.get("address", "")),
                "topics": ",".join(self._hex(item) for item in topics),
                "data": data,
            },
        )

    def _rollback_from(self, network: Network, block_number: int) -> None:
        """Remove cached findings at/after the first block no longer canonical."""
        hashes = self._canonical_hashes[network]
        for cached_number in tuple(hashes):
            if cached_number >= block_number:
                del hashes[cached_number]
        alerts = self._alerts[network]
        for event_id, alert in tuple(alerts.items()):
            if alert.block_number >= block_number:
                del alerts[event_id]
        if self._state_store:
            self._state_store.rollback(network.value, block_number)
        logger.warning(
            "chain_reorganization_detected",
            extra={"network": network.value, "block_number": block_number},
        )

    @staticmethod
    def _address_topic(address: str) -> str:
        return "0x" + address.lower().removeprefix("0x").rjust(64, "0")

    @staticmethod
    def _hex(value: Any) -> str:
        if isinstance(value, str):
            return value if value.startswith("0x") else "0x" + value
        if isinstance(value, int):
            return hex(value)
        hexadecimal = value.hex()
        return hexadecimal if hexadecimal.startswith("0x") else "0x" + hexadecimal
