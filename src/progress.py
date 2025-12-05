import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Dict

from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn


@dataclass
class ModelProgress:
    status: str = "pending"  # pending, running, completed, failed
    text_runs_total: int = 0
    text_runs_completed: int = 0
    image_runs_total: int = 0
    image_runs_completed: int = 0


@dataclass
class ProgressState:
    total_models: int = 0
    models: Dict[str, ModelProgress] = field(default_factory=dict)


class ProgressMonitor:
    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.state = ProgressState()
        self.console = Console()
        self._progress = Progress(
            TextColumn("[bold blue]{task.fields[model_id]}[/]"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total} runs"),
            TimeElapsedColumn(),
            console=self.console,
            expand=True,
        )
        self._task_ids: Dict[str, int] = {}

    def initialize(self, models_expected: Dict[str, ModelProgress]) -> None:
        self.state.models = models_expected
        self.state.total_models = len(models_expected)

        for model_id, mp in self.state.models.items():
            total_runs = mp.text_runs_total + mp.image_runs_total
            completed_runs = mp.text_runs_completed + mp.image_runs_completed
            task_id = self._progress.add_task(
                description="",
                total=total_runs if total_runs > 0 else 1,
                completed=completed_runs,
                model_id=model_id,
            )
            self._task_ids[model_id] = task_id

    def start(self) -> None:
        self._progress.start()

    def stop(self) -> None:
        self._progress.stop()

    def save_state(self) -> None:
        data = asdict(self.state)
        self.state_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def start_model(self, model_id: str) -> None:
        mp = self.state.models[model_id]
        mp.status = "running"
        self.save_state()

    def update_text_run(self, model_id: str) -> None:
        mp = self.state.models[model_id]
        mp.text_runs_completed += 1
        self._progress.update(self._task_ids[model_id], advance=1)
        self.save_state()

    def update_image_run(self, model_id: str) -> None:
        mp = self.state.models[model_id]
        mp.image_runs_completed += 1
        self._progress.update(self._task_ids[model_id], advance=1)
        self.save_state()

    def finish_model(self, model_id: str, status: str = "completed") -> None:
        mp = self.state.models[model_id]
        mp.status = status
        remaining = (
            mp.text_runs_total
            + mp.image_runs_total
            - mp.text_runs_completed
            - mp.image_runs_completed
        )
        if remaining > 0:
            self._progress.update(self._task_ids[model_id], advance=remaining)
        self.save_state()


