import statistics
from dataclasses import dataclass, asdict, field
from typing import List, Optional, Dict, Any


@dataclass
class RunMetrics:
    model_id: str
    scenario_id: str
    run_index: int
    modality: str  # "text" or "image"
    latency_ms: float
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    total_tokens: Optional[int]
    tokens_per_second: Optional[float]
    error: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AggregateMetrics:
    latency_ms_avg: Optional[float] = None
    latency_ms_std: Optional[float] = None
    latency_ms_min: Optional[float] = None
    latency_ms_max: Optional[float] = None
    tokens_per_second_avg: Optional[float] = None
    tokens_per_second_std: Optional[float] = None


@dataclass
class ModelBenchmarkResult:
    model_id: str
    hf_repo_id: str
    is_multimodal: bool
    model_size_parameters: Optional[float]
    status: str
    error: Optional[str] = None
    text_runs: List[RunMetrics] = field(default_factory=list)
    image_runs: List[RunMetrics] = field(default_factory=list)
    text_aggregates: AggregateMetrics = field(default_factory=AggregateMetrics)
    image_aggregates: AggregateMetrics = field(default_factory=AggregateMetrics)


def _compute_aggregates(runs: List[RunMetrics]) -> AggregateMetrics:
    if not runs:
        return AggregateMetrics()

    latencies = [r.latency_ms for r in runs if r.error is None]
    tps_values = [
        r.tokens_per_second for r in runs if r.tokens_per_second is not None and r.error is None
    ]

    agg = AggregateMetrics()
    if latencies:
        agg.latency_ms_avg = statistics.mean(latencies)
        agg.latency_ms_min = min(latencies)
        agg.latency_ms_max = max(latencies)
        agg.latency_ms_std = statistics.pstdev(latencies) if len(latencies) > 1 else 0.0

    if tps_values:
        agg.tokens_per_second_avg = statistics.mean(tps_values)
        agg.tokens_per_second_std = statistics.pstdev(tps_values) if len(tps_values) > 1 else 0.0

    return agg


def finalize_model_result(result: ModelBenchmarkResult) -> Dict[str, Any]:
    result.text_aggregates = _compute_aggregates(result.text_runs)
    result.image_aggregates = _compute_aggregates(result.image_runs)

    # Convert dataclasses to JSON-serializable dicts
    data = asdict(result)
    return data


