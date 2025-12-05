import time
from pathlib import Path
from typing import List

from PIL import Image

from .config_loader import ImageScenario, ModelConfig
from .metrics import RunMetrics
from .model_registry import LoadedVisionLanguageModel, generate_image_to_text
from .progress import ProgressMonitor


def _collect_image_paths(base: Path) -> List[Path]:
    """Return all image files if a directory is given, otherwise just the single file."""
    if base.is_dir():
        exts = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".JPEG"}
        return sorted(p for p in base.iterdir() if p.suffix in exts)
    return [base]


def run_image_scenario_for_model(
    model_cfg: ModelConfig,
    model: LoadedVisionLanguageModel,
    scenario: ImageScenario,
    progress: ProgressMonitor,
) -> List[RunMetrics]:
    runs: List[RunMetrics] = []

    image_paths = _collect_image_paths(scenario.image_path)

    for image_path in image_paths:
        image = Image.open(image_path).convert("RGB")

        for run_idx in range(1, scenario.runs + 1):
            start = time.perf_counter()
            try:
                text, token_count = generate_image_to_text(model, image, scenario.prompt)
                end = time.perf_counter()
                latency_ms = (end - start) * 1000.0
                tps = (token_count / (latency_ms / 1000.0)) if latency_ms > 0 and token_count > 0 else None

                rm = RunMetrics(
                    model_id=model_cfg.id,
                    scenario_id=scenario.id,
                    run_index=run_idx,
                    modality="image",
                    latency_ms=latency_ms,
                    input_tokens=None,
                    output_tokens=token_count,
                    total_tokens=token_count,
                    tokens_per_second=tps,
                    extra={"image_path": str(image_path), "generated_text": text},
                )
            except Exception as exc:  # noqa: BLE001
                end = time.perf_counter()
                latency_ms = (end - start) * 1000.0
                rm = RunMetrics(
                    model_id=model_cfg.id,
                    scenario_id=scenario.id,
                    run_index=run_idx,
                    modality="image",
                    latency_ms=latency_ms,
                    input_tokens=None,
                    output_tokens=None,
                    total_tokens=None,
                    tokens_per_second=None,
                    error=str(exc),
                    extra={"image_path": str(image_path)},
                )

            runs.append(rm)
            progress.update_image_run(model_cfg.id)

    return runs


