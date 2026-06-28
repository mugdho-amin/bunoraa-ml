import os
import json
import logging
import pickle
import hashlib
from abc import ABC, abstractmethod
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    class nn:
        class Module: pass

logger = logging.getLogger("bunoraa.ml.core")

@dataclass
class ModelMetadata:
    model_name: str
    model_version: str
    model_type: str
    framework: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metrics: Dict[str, float] = field(default_factory=dict)
    hyperparameters: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class BaseMLModel(ABC):
    MODEL_TYPE = "base"
    FRAMEWORK = "sklearn"
    
    def __init__(self, model_name: str, version: str = "1.0.0", config: Optional[Dict[str, Any]] = None):
        self.model_name = model_name
        self.version = version
        self.config = config or {}
        self.model = None
        self.is_fitted = False

class BaseNeuralNetwork(BaseMLModel):
    FRAMEWORK = "pytorch"
    
    def __init__(self, model_name: str, version: str = "1.0.0", config: Optional[Dict[str, Any]] = None):
        super().__init__(model_name, version, config)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if TORCH_AVAILABLE else None

    @abstractmethod
    def build_model(self): pass
