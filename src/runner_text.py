import time
from typing import List

from .config_loader import TextScenario, ModelConfig
from .metrics import RunMetrics
from .model_registry import LoadedTextModel, generate_text
from .progress import ProgressMonitor


def run_text_scenario_for_model(
    model_cfg: ModelConfig,
    model: LoadedTextModel,
    scenario: TextScenario,
    progress: ProgressMonitor,
) -> List[RunMetrics]:
    runs: List[RunMetrics] = []

    for run_idx in range(1, scenario.runs + 1):
        user_turns = "\n".join([f"User: {t['user']}" for t in scenario.conversation_turns])
        prompt_parts = []
        if scenario.system_prompt:
            prompt_parts.append(f"System: {scenario.system_prompt}")
        prompt_parts.append(user_turns)
        prompt_parts.append("Assistant:")
        prompt = "\n".join(prompt_parts)

        start = time.perf_counter()
        try:
            _, input_tokens, new_tokens, total_tokens = generate_text(model, prompt)
            end = time.perf_counter()
            latency_ms = (end - start) * 1000.0
            tps = (new_tokens / (latency_ms / 1000.0)) if latency_ms > 0 and new_tokens > 0 else None

            rm = RunMetrics(
                model_id=model_cfg.id,
                scenario_id=scenario.id,
                run_index=run_idx,
                modality="text",
                latency_ms=latency_ms,
                input_tokens=input_tokens,
                output_tokens=new_tokens,
                total_tokens=total_tokens,
                tokens_per_second=tps,
            )
        except Exception as exc:  # noqa: BLE001
            end = time.perf_counter()
            latency_ms = (end - start) * 1000.0
            rm = RunMetrics(
                model_id=model_cfg.id,
                scenario_id=scenario.id,
                run_index=run_idx,
                modality="text",
                latency_ms=latency_ms,
                input_tokens=None,
                output_tokens=None,
                total_tokens=None,
                tokens_per_second=None,
                error=str(exc),
            )

        runs.append(rm)
        progress.update_text_run(model_cfg.id)

    return runs


