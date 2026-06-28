from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, List, Optional
from decimal import Decimal

@dataclass
class UserInteraction:
    session_id: str
    user_id: Optional[int] = None
    anonymous_id: Optional[str] = None
    event_type: str = ""
    event_timestamp: datetime = field(default_factory=datetime.now)
    page_url: str = ""
    page_type: str = ""
    device_type: str = ""
    browser: str = ""
    os: str = ""
    ip_address: str = ""
    country: str = ""
    city: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ProductInteraction:
    product_id: int
    session_id: str
    user_id: Optional[int] = None
    interaction_type: str = "view"
    timestamp: datetime = field(default_factory=datetime.now)
    category_id: int = 0
    price: Decimal = Decimal("0.00")
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ConversionEvent:
    session_id: str
    user_id: Optional[int] = None
    event_type: str = ""
    order_id: Optional[int] = None
    order_total: Decimal = Decimal("0.00")
    event_timestamp: datetime = field(default_factory=datetime.now)
