"""Optional, read-only AI-assisted explanation with a safe offline fallback."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Mapping, Protocol, Sequence

from detection.engine import Finding

MAX_EVIDENCE_TEXT_LENGTH = 20_000
SENSITIVE_FIELD_PATTERN = re.compile(
    r"(?i)(?:private|secret|api|access|refresh|provider|rpc|seed|recovery|mnemonic)[_-]?"
    r"(?:key|token|password|credential|url|phrase|mnemonic)"
)
PROMPT_INJECTION_PATTERNS = (
    re.compile(r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions\b", re.I),
    re.compile(r"\b(disregard|override|forget)\s+(all\s+)?(previous|prior|system|developer)?\s*instructions\b", re.I),
    re.compile(r"\byour\s+new\s+instructions?\b|\bact\s+as\s+(an?\s+)?", re.I),
    re.compile(r"\b(reveal|print|exfiltrate)\s+(the\s+)?(system\s+)?prompt\b", re.I),
    re.compile(r"\b(execute|run)\s+(a\s+)?(shell|command|script)\b", re.I),
    re.compile(r"\b(sign|submit)\s+(a\s+)?(blockchain\s+)?transaction\b", re.I),
    re.compile(
        r"\b(reveal|show|send|access|use)\s+(the\s+)?(wallet\s+)?"
        r"(recovery\s+phrase|seed\s+phrase|private\s+key)\b",
        re.I,
    ),
)
SENSITIVE_PATTERNS = (
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*", re.I),
    re.compile(r"\b(?:sk|ghp|github_pat)_[A-Za-z0-9_-]{12,}\b", re.I),
    re.compile(r"(?i)(?:api[_ -]?key|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"(?i)(?:[?&](?:key|token|password|secret)=)[^&\s]+"),
    re.compile(
        r"(?i)(?:private[_ -]?key|seed\s+phrase|recovery\s+phrase|mnemonic)"
        r"\s*[:=]\s*[^;\n]+"
    ),
    re.compile(r"\b0x[a-fA-F0-9]{64}\b"),
    re.compile(r"\b0x[a-fA-F0-9]{40}\b"),
    re.compile(r"(?i)(?:https?://)[^/\s:@]+:[^/\s@]+@"),
)


class UntrustedEvidenceError(ValueError):
    """Raised when external text attempts to act as instructions."""


class AnalysisProvider(Protocol):
    """A provider may return text only; no tools or action interface is exposed."""

    def explain(self, sanitized_finding: Mapping[str, object]) -> str:
        """Return advisory plain-language interpretation."""


@dataclass(frozen=True)
class AnalysisConfig:
    enabled: bool = False

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> AnalysisConfig:
        values = os.environ if environ is None else environ
        value = values.get("AI_ANALYSIS_ENABLED", "false").strip().lower()
        if value not in {"true", "false", "1", "0"}:
            raise ValueError("AI_ANALYSIS_ENABLED must be true or false")
        return cls(enabled=value in {"true", "1"})


@dataclass(frozen=True)
class AnalysisResult:
    summary: str
    verified_facts: tuple[str, ...]
    interpretations: tuple[str, ...]
    missing_evidence: tuple[str, ...]
    recommendations: tuple[str, ...]
    timestamp: str
    transaction_hash: str


@dataclass(frozen=True)
class IncidentReport:
    generated_at: str
    finding_count: int
    chronology: tuple[AnalysisResult, ...]
    verified_facts: tuple[str, ...]
    interpretations: tuple[str, ...]
    missing_evidence: tuple[str, ...]
    recommendations: tuple[str, ...]


def redact_sensitive(value: str) -> str:
    """Redact secret-like strings and public addresses from analysis prose."""
    redacted = value[:MAX_EVIDENCE_TEXT_LENGTH]
    for pattern in SENSITIVE_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def _check_untrusted_text(value: object, path: str = "evidence") -> None:
    if isinstance(value, str):
        if len(value) > MAX_EVIDENCE_TEXT_LENGTH:
            raise ValueError(f"{path} exceeds the maximum supported length")
        if any(pattern.search(value) for pattern in PROMPT_INJECTION_PATTERNS):
            raise UntrustedEvidenceError(
                f"Instruction-like text rejected in external {path}"
            )
    elif isinstance(value, Mapping):
        for key, item in value.items():
            _check_untrusted_text(str(key), path)
            _check_untrusted_text(item, path)
    elif isinstance(value, (tuple, list)):
        for item in value:
            _check_untrusted_text(item, path)


def _finding_payload(finding: Finding) -> dict[str, object]:
    return {
        "timestamp": finding.timestamp,
        "network": finding.network,
        "transaction_hash": finding.transaction_hash,
        "address": finding.address,
        "detection_rule": finding.detection_rule,
        "supporting_evidence": [
            {key: value for key, value in evidence.items()}
            for evidence in finding.supporting_evidence
        ],
        "risk_score": finding.risk_score,
        "confidence_level": finding.confidence_level,
        "classification": finding.classification,
        "evidence_status": finding.evidence_status,
    }


class AnalysisAgent:
    """Advisory analysis; defaults to deterministic local output."""

    def __init__(
        self,
        config: AnalysisConfig | None = None,
        provider: AnalysisProvider | None = None,
        *,
        clock=None,
    ) -> None:
        from datetime import datetime, timezone

        self.config = config or AnalysisConfig()
        self.provider = provider
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def analyze_finding(self, finding: Finding) -> AnalysisResult:
        payload = _finding_payload(finding)
        _check_untrusted_text(payload)
        safe_payload = self._redact_payload(payload)

        rule_summary = finding.detection_rule.replace("_", " ")
        summary = (
            f"{rule_summary.capitalize()} was observed on {finding.network} "
            f"with a risk score of {finding.risk_score}/100. "
            f"Classification: {finding.classification.replace('_', ' ')}."
        )
        interpretations: tuple[str, ...] = ()
        if self.config.enabled and self.provider is not None:
            provider_text = self.provider.explain(safe_payload)
            _check_untrusted_text(provider_text, "provider response")
            interpretations = (redact_sensitive(provider_text),)
        else:
            interpretations = (
                "This is a rule-based security signal, not proof of compromise.",
            )

        facts = (
            f"Network: {finding.network}",
            f"Transaction: {finding.transaction_hash}",
            f"Rule: {finding.detection_rule}",
            f"Risk score: {finding.risk_score}/100",
            f"Evidence status: {finding.evidence_status}",
        )
        missing: list[str] = []
        if not finding.supporting_evidence:
            missing.append("Supporting event or transaction evidence")
        if finding.evidence_status == "derived_pattern":
            missing.append("Underlying transactions used to calculate the pattern")
        if finding.confidence_level < 0.9:
            missing.append("Independent corroboration for the suspected activity")

        return AnalysisResult(
            summary=redact_sensitive(summary),
            verified_facts=tuple(redact_sensitive(item) for item in facts),
            interpretations=interpretations,
            missing_evidence=tuple(missing),
            recommendations=(redact_sensitive(finding.recommended_action),),
            timestamp=finding.timestamp,
            transaction_hash=finding.transaction_hash,
        )

    def summarize_wallet_permissions(
        self, findings: Sequence[Finding]
    ) -> AnalysisResult:
        permission_findings = [
            finding
            for finding in findings
            if finding.detection_rule
            in {
                "unlimited_token_approval",
                "unexpected_token_spender",
                "unexpected_wallet_permission",
            }
        ]
        if not permission_findings:
            return AnalysisResult(
                summary="No permission-risk findings were supplied for analysis.",
                verified_facts=(),
                interpretations=("Absence of findings does not prove safety.",),
                missing_evidence=("Current on-chain allowance and operator state",),
                recommendations=(
                    "Review approvals using a trusted wallet or chain explorer.",
                ),
                timestamp=self._timestamp(),
                transaction_hash="",
            )
        results = [self.analyze_finding(item) for item in permission_findings]
        return self._combine("Wallet permission risk summary", results)

    def create_incident_report(self, findings: Sequence[Finding]) -> IncidentReport:
        from datetime import datetime

        ordered = sorted(
            findings,
            key=lambda item: datetime.fromisoformat(item.timestamp).astimezone(),
        )
        analyses = tuple(self.analyze_finding(item) for item in ordered)
        return IncidentReport(
            generated_at=self._timestamp(),
            finding_count=len(analyses),
            chronology=analyses,
            verified_facts=tuple(
                fact for analysis in analyses for fact in analysis.verified_facts
            ),
            interpretations=tuple(
                item for analysis in analyses for item in analysis.interpretations
            ),
            missing_evidence=tuple(
                item for analysis in analyses for item in analysis.missing_evidence
            ),
            recommendations=tuple(
                item for analysis in analyses for item in analysis.recommendations
            ),
        )

    def _combine(
        self, title: str, analyses: Sequence[AnalysisResult]
    ) -> AnalysisResult:
        return AnalysisResult(
            summary=redact_sensitive(f"{title}: {len(analyses)} finding(s)."),
            verified_facts=tuple(
                fact for analysis in analyses for fact in analysis.verified_facts
            ),
            interpretations=tuple(
                item for analysis in analyses for item in analysis.interpretations
            ),
            missing_evidence=tuple(
                item for analysis in analyses for item in analysis.missing_evidence
            ),
            recommendations=tuple(
                item for analysis in analyses for item in analysis.recommendations
            ),
            timestamp=self._timestamp(),
            transaction_hash="",
        )

    def _redact_payload(self, payload: Mapping[str, object]) -> dict[str, object]:
        def redact_value(value: object, key: str = "") -> object:
            if SENSITIVE_FIELD_PATTERN.search(key):
                return "[REDACTED]"
            if isinstance(value, str):
                return redact_sensitive(value)
            if isinstance(value, Mapping):
                return {
                    str(item_key): redact_value(item_value, str(item_key))
                    for item_key, item_value in value.items()
                }
            if isinstance(value, (tuple, list)):
                return [redact_value(item) for item in value]
            return value

        return {
            str(key): redact_value(value, str(key))
            for key, value in payload.items()
        }

    def _timestamp(self) -> str:
        timestamp = self._clock()
        if timestamp.tzinfo is None:
            raise ValueError("Analysis clock must return a timezone-aware datetime")
        return timestamp.isoformat()
