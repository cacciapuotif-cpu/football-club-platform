"""
Configuration for the multi-task player progress framework.
"""

from pathlib import Path
from typing import Dict, List

# Use absolute path based on this file location
MODEL_PATH = Path(__file__).parent.parent.parent.parent / "models" / "player_multi_task_net.pt"

TASKS: List[str] = [
    "injury_risk",
    "technical_progress",
    "tactical_progress",
    "psychological_progress",
]

PROGRESS_LABELS: Dict[int, str] = {
    0: "worsening",
    1: "stable",
    2: "improving",
}

# Updated by TEAM 2 based on actual engineered features
INPUT_DIM: int = 18
HIDDEN_DIM: int = 64

LOSS_WEIGHTS: Dict[str, float] = {
    "injury_risk": 1.0,
    "technical_progress": 1.0,
    "tactical_progress": 1.0,
    "psychological_progress": 1.0,
}

WINDOWS: Dict[str, int] = {
    "short_term": 7,
    "medium_term": 28,
}

