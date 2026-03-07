from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple

Coordinate = Tuple[float, float]


class ServiceType(str, Enum):
    FEEDING = "上门喂养"
    BOARDING = "上门托管"
    GROOMING = "上门洗护"


class WorkerStatus(str, Enum):
    PENDING = "待认证"
    VERIFIED = "已认证"
    REJECTED = "已拒绝"


class OrderStatus(str, Enum):
    CREATED = "待分配"
    ASSIGNED = "已分配"
    IN_SERVICE = "服务中"
    COMPLETED = "已完成"
    SETTLED = "已结算"


@dataclass
class Worker:
    worker_id: str
    name: str
    location: Coordinate
    status: WorkerStatus = WorkerStatus.PENDING
    rating: float = 5.0
    rating_count: int = 0
    certification_docs: List[str] = field(default_factory=list)


@dataclass
class Customer:
    customer_id: str
    name: str
    location: Coordinate


@dataclass
class Order:
    order_id: str
    customer_id: str
    service_type: ServiceType
    service_address: Coordinate
    amount: float
    assigned_worker_id: Optional[str] = None
    status: OrderStatus = OrderStatus.CREATED


@dataclass
class Settlement:
    order_id: str
    gross_amount: float
    platform_fee: float
    worker_income: float
