import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import numpy as np
from app.core.config import settings

logger = logging.getLogger("bunoraa.ml.features")

@dataclass
class FeatureDefinition:
    name: str
    dtype: str
    description: str = ""
    entity: str = ""
    computation_fn: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    ttl_seconds: int = 3600
    is_realtime: bool = False
    default_value: Any = None

class FeatureBackend(ABC):
    @abstractmethod
    def get(self, key: str) -> Optional[Any]: pass
    @abstractmethod
    def set(self, key: str, value: Any, ttl: Optional[int] = None): pass
    @abstractmethod
    def delete(self, key: str): pass
    @abstractmethod
    def get_batch(self, keys: List[str]) -> Dict[str, Any]: pass

class RedisBackend(FeatureBackend):
    def __init__(self, redis_url: str, prefix: str = "bunoraa:features:"):
        self.prefix = prefix
        self._client = None
        self._redis_url = redis_url

    @property
    def client(self):
        if self._client is None:
            import redis
            self._client = redis.from_url(self._redis_url)
        return self._client

    def _key(self, key: str) -> str: return f"{self.prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        try:
            value = self.client.get(self._key(key))
            return json.loads(value) if value else None
        except Exception: return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        try: self.client.set(self._key(key), json.dumps(value), ex=ttl)
        except Exception: pass

    def delete(self, key: str):
        try: self.client.delete(self._key(key))
        except Exception: pass

    def get_batch(self, keys: List[str]) -> Dict[str, Any]:
        try:
            values = self.client.mget([self._key(k) for k in keys])
            return {k: json.loads(v) for k, v in zip(keys, values) if v}
        except Exception: return {}

class FeatureStore:
    def __init__(self, backend: FeatureBackend):
        self.backend = backend
        self._features: Dict[str, FeatureDefinition] = {}
        self._groups: Dict[str, List[str]] = {}

    def get_feature_group(self, group_name: str, entity_id: str) -> Dict[str, Any]:
        if group_name not in self._groups: return {}
        feature_names = self._groups[group_name]
        keys = [f"{name}:{entity_id}" for name in feature_names]
        return self.backend.get_batch(keys)

_store: Optional[FeatureStore] = None

def get_feature_store() -> FeatureStore:
    global _store
    if _store is None:
        backend = RedisBackend(settings.REDIS_URL)
        _store = FeatureStore(backend=backend)
    return _store
