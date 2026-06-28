import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
from app.registry.manager import get_registry

logger = logging.getLogger("bunoraa.ml.services.fraud")

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class RiskScore:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)
    recommendation: str = ""
    
    def to_dict(self):
        return asdict(self)

class FraudService:
    def __init__(self):
        self.registry = get_registry()
        self.thresholds = {
            RiskLevel.LOW: 0.2,
            RiskLevel.MEDIUM: 0.5,
            RiskLevel.HIGH: 0.7,
            RiskLevel.CRITICAL: 0.9,
        }

    def assess_order_risk(
        self,
        order_data: Dict[str, Any],
        user_data: Optional[Dict[str, Any]] = None
    ) -> RiskScore:
        factors = []
        scores = []
        
        try:
            # Rule-based checks (adapted from original)
            rule_score, rule_factors = self._apply_rules(order_data, user_data)
            scores.append(rule_score)
            factors.extend(rule_factors)
            
            # ML Model Prediction
            model_entry = self.registry.get_production_model("fraud_detector")
            if model_entry:
                model = self.registry.load_model(model_entry.model_id)
                # prediction = model.predict(order_data, user_data)
                # scores.append(prediction['score'])
                # factors.extend(prediction['factors'])
                pass
            
            # Final score calculation
            final_score = sum(scores) / len(scores) if scores else 0.1
            level = self._get_risk_level(final_score)
            
            return RiskScore(
                score=final_score,
                level=level.value,
                factors=list(set(factors)),
                recommendation=self._get_recommendation(level)
            )
        except Exception as e:
            logger.error(f"Fraud assessment failed: {e}")
            return RiskScore(score=0.3, level="medium", factors=["assessment_error"])

    def _apply_rules(self, order_data: Dict, user_data: Optional[Dict]) -> Tuple[float, List[str]]:
        factors = []
        score = 0.0
        
        total_amount = float(order_data.get("total_amount", 0))
        if total_amount > 1000:
            score += 0.4
            factors.append("high_value_order")
            
        if order_data.get("shipping_method") == "express" and total_amount > 500:
            score += 0.2
            factors.append("express_high_value")
            
        return min(score, 1.0), factors

    def _get_risk_level(self, score: float) -> RiskLevel:
        if score >= self.thresholds[RiskLevel.CRITICAL]: return RiskLevel.CRITICAL
        if score >= self.thresholds[RiskLevel.HIGH]: return RiskLevel.HIGH
        if score >= self.thresholds[RiskLevel.MEDIUM]: return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def _get_recommendation(self, level: RiskLevel) -> str:
        if level == RiskLevel.CRITICAL: return "Block and investigate"
        if level == RiskLevel.HIGH: return "Hold for manual review"
        if level == RiskLevel.MEDIUM: return "Monitor closely"
        return "Process normally"
