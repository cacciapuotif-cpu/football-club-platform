"""
PyTorch multi-task model for player progress prediction.
"""

from __future__ import annotations

from typing import Dict

import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import HIDDEN_DIM, INPUT_DIM


class PlayerMultiTaskNet(nn.Module):
    def __init__(self, input_dim: int = INPUT_DIM, hidden_dim: int = HIDDEN_DIM):
        super().__init__()

        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)

        self.head_injury = nn.Linear(hidden_dim, 1)
        self.head_technical = nn.Linear(hidden_dim, 3)
        self.head_tactical = nn.Linear(hidden_dim, 3)
        self.head_psychological = nn.Linear(hidden_dim, 3)

    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))

        return {
            "injury_logit": self.head_injury(x),
            "technical_logits": self.head_technical(x),
            "tactical_logits": self.head_tactical(x),
            "psych_logits": self.head_psychological(x),
        }


def create_default_model() -> PlayerMultiTaskNet:
    return PlayerMultiTaskNet(INPUT_DIM, HIDDEN_DIM)

