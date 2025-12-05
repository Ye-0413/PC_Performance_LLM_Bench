import argparse
import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any

from .config_loader import (
    load_models_config,
    load_scenarios_config,
    load_benchmark_config,
    ensure_directories,
    ModelConfig,
)
from .metrics import ModelBenchmarkResult, finalize_model_result
from .model_registry import (
    load_text_model,
    load_vision_language_model,
    estimate_model_params,
    ensure_model_available,
    check_ollama_service,
)
from .progress import ProgressMonitor, ModelProgress
from .runner_text import run_text_scenario_for_model
from .runner_image import run_image_scenario_for_model


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SystemTest LLM benchmark runner")
    parser.add_argument(
        "--models",
        type=str,
        default="all",
        help="Comma-separated list of model ids to run, or 'all'.",
    )
    parser.add_argument(
        "--text-only",
        action="store_true",
        help="Run only text scenarios.",
    )
    parser.add_argument(
        "--image-only",
        action="store_true",
        help="Run only image scenarios.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="",
        help="Optional custom output JSON path.",
    )
    parser.add_argument(
        "--resume-from",
        type=str,
        default="",
        help="Optional path to an existing benchmark JSON to resume from.",
    )
    parser.add_argument(
        "--ollama-only",
        action="store_true",
        help="Run only models with Ollama backend.",
    )
    return parser.parse_args()


def _select_models(all_models: List[ModelConfig], selector: str) -> List[ModelConfig]:
    enabled_models = [m for m in all_models if m.enabled]
    if selector == "all":
        return enabled_models
    wanted = {s.strip() for s in selector.split(",") if s.strip()}
    return [m for m in enabled_models if m.id in wanted]


def _count_images(path: Path) -> int:
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".JPEG"}
    if path.is_dir():
        return sum(1 for p in path.iterdir() if p.suffix in exts)
    return 1


def _load_resume(path: Path) -> Dict[str, Any]:
    if not path or not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data


def main() -> None:
    args = _parse_args()

    models_cfg = load_models_config()
    scenarios_cfg = load_scenarios_config()
    benchmark_cfg = load_benchmark_config()
    ensure_directories(benchmark_cfg)

    selected_models = _select_models(models_cfg, args.models)

    # Filter to Ollama-only if requested
    if args.ollama_only:
        selected_models = [m for m in selected_models if m.backend == "ollama"]
        if not selected_models:
            print("[WARNING] --ollama-only specified but no Ollama models found in selection.")
            print("[WARNING] Make sure you have Ollama models enabled in config/models.yaml")
            return

    resume_path = Path(args.resume_from) if args.resume_from else None
    resume_data = _load_resume(resume_path) if resume_path else {}
    completed_model_ids = {
        m.get("model_id")
        for m in resume_data.get("models", [])
        if m.get("status") == "completed" and m.get("model_id")
    }

    # Determine output path (reuse resume file if provided and no explicit output)
    if args.output:
        out_path = Path(args.output)
    elif resume_path:
        out_path = resume_path
    else:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        out_path = benchmark_cfg.output_dir / f"benchmark_{ts}.json"

    # --------------------
    # Pre-Stage 1: Check Ollama service if any models use Ollama backend
    # --------------------
    failed_stage1: Dict[str, str] = {}
    ollama_models = [m for m in selected_models if m.backend == "ollama" and m.id not in completed_model_ids]
    if ollama_models:
        print("[Pre-Stage 1] Checking Ollama service availability...")
        if not check_ollama_service():
            print("[Pre-Stage 1] WARNING: Ollama service is not running or not accessible.")
            print("[Pre-Stage 1] Ollama models will be skipped. To use Ollama:")
            print("[Pre-Stage 1]   1. Install Ollama: curl -fsSL https://ollama.com/install.sh | sh")
            print("[Pre-Stage 1]   2. Start Ollama service (usually auto-starts on first use)")
            print("[Pre-Stage 1]   3. Verify: ollama list")
            for m in ollama_models:
                failed_stage1[m.id] = "Ollama service not available"
        else:
            print("[Pre-Stage 1] Ollama service is available.")

    # --------------------
    # Stage 1: Ensure all selected models are downloaded / cached
    # --------------------
    print("[Stage 1] Ensuring all selected models are available locally...")
    for m in selected_models:
        if m.id in completed_model_ids:
            continue
        # Skip Ollama models if service is unavailable (already marked in failed_stage1)
        if m.backend == "ollama" and m.id in failed_stage1:
            continue
        try:
            ensure_model_available(m)
        except Exception as exc:  # noqa: BLE001
            msg = f"Stage 1 failed for model {m.id}: {exc}"
            print(f"[Stage 1] {msg}")
            failed_stage1[m.id] = msg
    print("[Stage 1] All selected models are available. Proceeding to evaluation.")

    # --------------------
    # Stage 2: Evaluation with progress monitor
    # --------------------
    models_expected: Dict[str, ModelProgress] = {}
    for m in selected_models:
        text_runs_total = 0 if args.image_only else sum(s.runs for s in scenarios_cfg["text"])
        image_runs_total = 0
        if m.is_multimodal and not args.text_only:
            for s in scenarios_cfg["image"]:
                image_runs_total += s.runs * _count_images(s.image_path)

        if m.id in completed_model_ids:
            models_expected[m.id] = ModelProgress(
                status="completed",
                text_runs_total=text_runs_total,
                text_runs_completed=text_runs_total,
                image_runs_total=image_runs_total,
                image_runs_completed=image_runs_total,
            )
        elif m.id in failed_stage1:
            models_expected[m.id] = ModelProgress(
                status="failed",
                text_runs_total=text_runs_total,
                text_runs_completed=0,
                image_runs_total=image_runs_total,
                image_runs_completed=0,
            )
        else:
            models_expected[m.id] = ModelProgress(
                status="pending",
                text_runs_total=text_runs_total,
                image_runs_total=image_runs_total,
            )

    monitor = ProgressMonitor(state_path=benchmark_cfg.progress_state_path)
    monitor.initialize(models_expected)

    results: List[Dict] = resume_data.get("models", [])

    run_metadata = resume_data.get("run_metadata", {}) or {
        "timestamp_start": datetime.now(timezone.utc).isoformat(),
        "host_name": socket.gethostname(),
    }
    run_metadata["resume"] = bool(resume_data)

    monitor.start()
    try:
        for m in selected_models:
            if m.id in completed_model_ids:
                continue

            monitor.start_model(m.id)

            if m.id in failed_stage1:
                model_result = ModelBenchmarkResult(
                    model_id=m.id,
                    hf_repo_id=m.hf_repo_id,
                    is_multimodal=m.is_multimodal,
                    model_size_parameters=estimate_model_params(m),
                    status="failed",
                    error=failed_stage1[m.id],
                )
                results.append(finalize_model_result(model_result))
                monitor.finish_model(m.id, status="failed")
            else:
                try:
                    model_result = ModelBenchmarkResult(
                        model_id=m.id,
                        hf_repo_id=m.hf_repo_id,
                        is_multimodal=m.is_multimodal,
                        model_size_parameters=estimate_model_params(m),
                        status="completed",
                    )

                    # Text runs
                    if not args.image_only:
                        text_model = load_text_model(m, device="cpu")
                        for scenario in scenarios_cfg["text"]:
                            model_result.text_runs.extend(
                                run_text_scenario_for_model(
                                    model_cfg=m,
                                    model=text_model,
                                    scenario=scenario,
                                    progress=monitor,
                                )
                            )

                    # Image runs
                    if m.is_multimodal and not args.text_only:
                        vl_model = load_vision_language_model(m, device="cpu")
                        for scenario in scenarios_cfg["image"]:
                            model_result.image_runs.extend(
                                run_image_scenario_for_model(
                                    model_cfg=m,
                                    model=vl_model,
                                    scenario=scenario,
                                    progress=monitor,
                                )
                            )

                    results.append(finalize_model_result(model_result))
                    monitor.finish_model(m.id, status=model_result.status)
                except Exception as exc:  # noqa: BLE001
                    model_result = ModelBenchmarkResult(
                        model_id=m.id,
                        hf_repo_id=m.hf_repo_id,
                        is_multimodal=m.is_multimodal,
                        model_size_parameters=estimate_model_params(m),
                        status="failed",
                        error=str(exc),
                    )
                    results.append(finalize_model_result(model_result))
                    monitor.finish_model(m.id, status="failed")

            # Write partial results after each model to support resume
            partial = {
                "run_metadata": run_metadata,
                "models": results,
            }
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(partial, indent=2), encoding="utf-8")
    finally:
        monitor.stop()

    run_metadata["timestamp_end"] = datetime.utcnow().isoformat() + "Z"

    output = {
        "run_metadata": run_metadata,
        "models": results,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()


