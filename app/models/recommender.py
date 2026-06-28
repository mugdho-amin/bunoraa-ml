import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Optional, Dict, Any, Tuple
import numpy as np
from app.core.base import BaseNeuralNetwork

class NCFNetwork(nn.Module):
    def __init__(self, num_users: int, num_items: int, embedding_dim: int = 64, mlp_hidden_dims: List[int] = None, dropout: float = 0.2):
        super().__init__()
        mlp_hidden_dims = mlp_hidden_dims or [128, 64, 32]
        self.gmf_user_embedding = nn.Embedding(num_users, embedding_dim)
        self.gmf_item_embedding = nn.Embedding(num_items, embedding_dim)
        self.mlp_user_embedding = nn.Embedding(num_users, embedding_dim)
        self.mlp_item_embedding = nn.Embedding(num_items, embedding_dim)
        
        layers = []
        prev_dim = embedding_dim * 2
        for hidden_dim in mlp_hidden_dims:
            layers.extend([nn.Linear(prev_dim, hidden_dim), nn.ReLU(), nn.Dropout(dropout)])
            prev_dim = hidden_dim
        self.mlp = nn.Sequential(*layers)
        self.neumf = nn.Linear(embedding_dim + mlp_hidden_dims[-1], 1)

    def forward(self, user_ids: torch.Tensor, item_ids: torch.Tensor) -> torch.Tensor:
        gmf_user = self.gmf_user_embedding(user_ids)
        gmf_item = self.gmf_item_embedding(item_ids)
        gmf_output = gmf_user * gmf_item
        mlp_user = self.mlp_user_embedding(user_ids)
        mlp_item = self.mlp_item_embedding(item_ids)
        mlp_input = torch.cat([mlp_user, mlp_item], dim=-1)
        mlp_output = self.mlp(mlp_input)
        combined = torch.cat([gmf_output, mlp_output], dim=-1)
        return torch.sigmoid(self.neumf(combined).squeeze(-1))

class NeuralCollaborativeFiltering(BaseNeuralNetwork):
    def build_model(self) -> nn.Module:
        return NCFNetwork(
            num_users=self.config.get("num_users", 1000),
            num_items=self.config.get("num_items", 1000),
            embedding_dim=self.config.get("embedding_dim", 64)
        )

    def predict(self, user_id: int, item_ids: List[int]) -> np.ndarray:
        self.model.eval()
        with torch.no_grad():
            u = torch.LongTensor([user_id] * len(item_ids)).to(self.device)
            i = torch.LongTensor(item_ids).to(self.device)
            scores = self.model(u, i)
            return scores.cpu().numpy()
