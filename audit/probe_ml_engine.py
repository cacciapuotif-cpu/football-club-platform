from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

import numpy as np
import torch

from app.ml.models.readiness_pytorch import ReadinessPyTorchService
from app.ml.models.wellness_pytorch_model import WellnessPyTorchService, FEATURE_NAMES as WELLNESS_FEATURES
from app.ml.player_progress.config import INPUT_DIM, MODEL_PATH
from app.ml.player_progress.inference import _load_model


def serializable(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    if isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    return obj


def checkpoint_summary(path: Path):
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    summary = {
        "path": str(path.relative_to(ROOT)),
        "bytes": path.stat().st_size,
        "type": type(ckpt).__name__,
    }
    if isinstance(ckpt, dict):
        summary["keys"] = sorted(str(k) for k in ckpt.keys())
        for key in ["model_version", "is_trained", "last_training_date", "feature_names", "feature_mean", "feature_std"]:
            if key in ckpt:
                summary[key] = serializable(ckpt[key])
        if "model_state_dict" in ckpt:
            tensors = ckpt["model_state_dict"]
        else:
            tensors = ckpt
        tensor_values = [v.detach().float().flatten() for v in tensors.values() if torch.is_tensor(v)]
        if tensor_values:
            flat = torch.cat(tensor_values)
            summary["tensor_count"] = len(tensor_values)
            summary["param_count"] = int(flat.numel())
            summary["mean"] = float(flat.mean())
            summary["std"] = float(flat.std())
            summary["abs_sum"] = float(flat.abs().sum())
    return summary


def run_readiness():
    path = BACKEND / "app/ml/models/readiness_pytorch.pt"
    service = ReadinessPyTorchService(path)
    a = {"age_years": 22.0, "position_code": 2.0, "session_load": 650.0, "wellness_score": 75.0}
    b = {"age_years": 22.0, "position_code": 2.0, "session_load": 650.0, "wellness_score": 75.0}
    c = {"age_years": 34.0, "position_code": 4.0, "session_load": 900.0, "wellness_score": 40.0}
    return {"same_1": service.predict(a), "same_2": service.predict(b), "different": service.predict(c)}


def run_wellness():
    path = BACKEND / "app/ml/models/wellness_pytorch.pt"
    service = WellnessPyTorchService(path)
    base = {name: 50.0 for name in WELLNESS_FEATURES}
    high = {name: 90.0 for name in WELLNESS_FEATURES}
    low = {name: 10.0 for name in WELLNESS_FEATURES}
    return {"feature_names": WELLNESS_FEATURES, "base": service.predict(base), "high": service.predict(high), "low": service.predict(low)}


def run_progress():
    model = _load_model()
    if model is None:
        return {"loaded": False, "model_path": str(MODEL_PATH)}
    x1 = torch.zeros((1, INPUT_DIM), dtype=torch.float32)
    x2 = torch.ones((1, INPUT_DIM), dtype=torch.float32)
    with torch.no_grad():
        y1 = model(x1)
        y1b = model(x1)
        y2 = model(x2)
    def pack(out):
        return {k: v.detach().cpu().numpy().round(6).tolist() for k, v in out.items()}
    return {"loaded": True, "model_path": str(MODEL_PATH), "zeros_1": pack(y1), "zeros_2": pack(y1b), "ones": pack(y2)}


def main():
    paths = [
        BACKEND / "app/ml/models/readiness_pytorch.pt",
        BACKEND / "app/ml/models/performance_pytorch.pt",
        BACKEND / "app/ml/models/wellness_pytorch.pt",
        BACKEND / "models/player_multi_task_net.pt",
    ]
    result = {
        "torch_version": torch.__version__,
        "checkpoints": [checkpoint_summary(p) for p in paths if p.exists()],
        "readiness_predictions": run_readiness(),
        "wellness_predictions": run_wellness(),
        "player_progress_forward": run_progress(),
    }
    print(json.dumps(result, indent=2, default=serializable))


if __name__ == "__main__":
    main()
