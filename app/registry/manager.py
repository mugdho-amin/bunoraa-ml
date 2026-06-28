import os
import json
import shutil
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Type
from dataclasses import dataclass, field, asdict
from enum import Enum
from app.core.config import settings

logger = logging.getLogger("bunoraa.ml.registry")

class ModelStatus(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    FAILED = "failed"

@dataclass
class ModelEntry:
    model_id: str
    model_name: str
    version: str
    model_type: str
    framework: str
    status: str
    artifact_path: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    deployed_at: Optional[str] = None
    metrics: Dict[str, float] = field(default_factory=dict)
    training_data_hash: str = ""
    num_training_samples: int = 0
    training_time_seconds: float = 0.0
    tags: List[str] = field(default_factory=list)
    description: str = ""
    notes: str = ""
    traffic_percentage: float = 0.0
    is_shadow: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModelEntry":
        return cls(**data)

class ModelRegistry:
    def __init__(self, registry_path: Optional[Path] = None):
        self.registry_path = registry_path or Path(settings.MODEL_REGISTRY_PATH)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        self.models_path = self.registry_path / "models"
        self.models_path.mkdir(exist_ok=True)
        self.registry_file = self.registry_path / "registry.json"
        self._entries: Dict[str, ModelEntry] = {}
        self._load_registry()

    def _load_registry(self):
        if self.registry_file.exists():
            try:
                with open(self.registry_file) as f:
                    data = json.load(f)
                    self._entries = {
                        k: ModelEntry.from_dict(v) 
                        for k, v in data.get("models", {}).items()
                    }
            except Exception as e:
                logger.error(f"Failed to load registry: {e}")
                self._entries = {}

    def _save_registry(self):
        data = {
            "models": {k: v.to_dict() for k, v in self._entries.items()},
            "updated_at": datetime.utcnow().isoformat()
        }
        with open(self.registry_file, 'w') as f:
            json.dump(data, f, indent=2)

    def get_production_model(self, model_name: str) -> Optional[ModelEntry]:
        models = [e for e in self._entries.values() if e.model_name == model_name and e.status == ModelStatus.PRODUCTION.value]
        models.sort(key=lambda x: x.created_at, reverse=True)
        return models[0] if models else None

    def load_model(self, model_id: str, model_class: Optional[Type] = None) -> Any:
        entry = self._entries.get(model_id)
        if not entry:
            raise ValueError(f"Model not found: {model_id}")
        artifact_path = Path(entry.artifact_path)
        if model_class and hasattr(model_class, 'load'):
            return model_class.load(artifact_path)
        if (artifact_path / "model.pt").exists():
            import torch
            return torch.load(artifact_path / "model.pt")
        elif (artifact_path / "model.pkl").exists():
            import pickle
            with open(artifact_path / "model.pkl", 'rb') as f:
                return pickle.load(f)
        else:
            raise ValueError(f"Cannot determine how to load model from {artifact_path}")

_registry: Optional[ModelRegistry] = None

def get_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
