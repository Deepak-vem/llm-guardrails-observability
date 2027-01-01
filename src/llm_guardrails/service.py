"""Service layer: batch guardrail analysis with cost/latency telemetry."""
from __future__ import annotations
from typing import Any
from .core import Metrics, Trace, guard
from .logging_config import get_logger

logger = get_logger(__name__)

class ValidationError(ValueError):
    """Raised when a request payload fails validation."""

def _number(value: Any, field: str, minimum: float = 0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < minimum:
        raise ValidationError(f"{field} must be a number >= {minimum}")
    return float(value)

def analyze_requests(requests: list[dict[str, Any]], input_rate_per_1k: float = 0.0,
                     output_rate_per_1k: float = 0.0) -> dict[str, Any]:
    if not isinstance(requests, list) or not requests:
        raise ValidationError("requests must be a non-empty array")
    input_rate = _number(input_rate_per_1k, "input_rate_per_1k")
    output_rate = _number(output_rate_per_1k, "output_rate_per_1k")
    metrics, decisions, total_cost = Metrics(), [], 0.0
    for index, request in enumerate(requests):
        if not isinstance(request, dict):
            raise ValidationError(f"requests[{index}] must be an object")
        text = request.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValidationError(f"requests[{index}].text is required")
        decision = guard(text)
        trace = Trace(model=str(request.get("model", "unknown")),
                      input_tokens=int(_number(request.get("input_tokens", 0), "input_tokens")),
                      output_tokens=int(_number(request.get("output_tokens", 0), "output_tokens")),
                      latency_ms=_number(request.get("latency_ms", 0), "latency_ms"),
                      blocked=not decision["allowed"])
        metrics.add(trace)
        cost = trace.estimated_cost(input_rate, output_rate)
        total_cost += cost
        decisions.append({**decision, "model": trace.model, "estimated_cost": cost})
    summary = metrics.summary()
    summary["total_estimated_cost"] = round(total_cost, 6)
    summary["decisions"] = decisions
    logger.info("guardrail_batch", extra={"requests": summary["requests"], "blocked": summary["blocked"]})
    return summary

def run_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("payload must be a JSON object")
    return analyze_requests(payload.get("requests", []),
                            payload.get("input_rate_per_1k", 0.0),
                            payload.get("output_rate_per_1k", 0.0))
