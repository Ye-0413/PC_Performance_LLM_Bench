import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any, Optional

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


@dataclass
class ModelConfig:
    id: str
    hf_repo_id: str
    task_type: str
    is_multimodal: bool
    max_new_tokens: int
    temperature: float
    top_p: float
    enabled: bool = True
    backend: str = "huggingface"  # "huggingface" or "ollama"
    ollama_model_name: Optional[str] = None  # Required if backend == "ollama"


@dataclass
class TextScenario:
    id: str
    description: str
    runs: int
    system_prompt: str
    conversation_turns: List[Dict[str, str]]


@dataclass
class ImageScenario:
    id: str
    description: str
    runs: int
    image_path: Path
    prompt: str


@dataclass
class BenchmarkConfig:
    output_dir: Path
    progress_state_path: Path
    progress_update_interval_runs: int
    timeout_per_request_sec: int
    seed: int


def _load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_models_config() -> List[ModelConfig]:
    cfg = _load_yaml(CONFIG_DIR / "models.yaml")
    models_raw = cfg.get("models", [])
    models: List[ModelConfig] = []
    for m in models_raw:
        backend = m.get("backend", "huggingface")
        ollama_model_name = m.get("ollama_model_name")
        
        # Validate: if backend is ollama, ollama_model_name must be provided
        if backend == "ollama" and not ollama_model_name:
            raise ValueError(
                f"Model '{m['id']}' has backend='ollama' but missing 'ollama_model_name' field. "
                "Please add 'ollama_model_name' to the model configuration."
            )
        
        models.append(
            ModelConfig(
                id=m["id"],
                hf_repo_id=m["hf_repo_id"],
                task_type=m.get("task_type", "text-generation"),
                is_multimodal=bool(m.get("is_multimodal", False)),
                max_new_tokens=int(m.get("max_new_tokens", 128)),
                temperature=float(m.get("temperature", 0.7)),
                top_p=float(m.get("top_p", 0.9)),
                enabled=bool(m.get("enabled", True)),
                backend=backend,
                ollama_model_name=ollama_model_name,
            )
        )
    return models


def load_scenarios_config() -> Dict[str, List[Any]]:
    cfg = _load_yaml(CONFIG_DIR / "scenarios.yaml")

    text_scenarios: List[TextScenario] = []
    for s in cfg.get("text_conversations", []):
        text_scenarios.append(
            TextScenario(
                id=s["id"],
                description=s.get("description", ""),
                runs=int(s.get("runs", 20)),
                system_prompt=s.get("system_prompt", ""),
                conversation_turns=s.get("conversation_turns", []),
            )
        )

    image_scenarios: List[ImageScenario] = []
    for s in cfg.get("image_conversations", []):
        image_path = PROJECT_ROOT / s["image_path"]
        image_scenarios.append(
            ImageScenario(
                id=s["id"],
                description=s.get("description", ""),
                runs=int(s.get("runs", 10)),
                image_path=image_path,
                prompt=s["prompt"],
            )
        )

    return {
        "text": text_scenarios,
        "image": image_scenarios,
    }


def load_benchmark_config() -> BenchmarkConfig:
    cfg_path = CONFIG_DIR / "benchmark.yaml"
    raw = _load_yaml(cfg_path).get("benchmark", {}) if cfg_path.exists() else {}

    output_dir = PROJECT_ROOT / raw.get("output_dir", "results/benchmarks")
    progress_state_path = PROJECT_ROOT / raw.get("progress_state_path", "results/progress.json")

    return BenchmarkConfig(
        output_dir=output_dir,
        progress_state_path=progress_state_path,
        progress_update_interval_runs=int(raw.get("progress_update_interval_runs", 1)),
        timeout_per_request_sec=int(raw.get("timeout_per_request_sec", 120)),
        seed=int(raw.get("seed", 42)),
    )


def ensure_directories(benchmark_cfg: BenchmarkConfig) -> None:
    os.makedirs(benchmark_cfg.output_dir, exist_ok=True)
    os.makedirs(benchmark_cfg.progress_state_path.parent, exist_ok=True)


