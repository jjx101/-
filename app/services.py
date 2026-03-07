from __future__ import annotations

import math
from dataclasses import asdict
from typing import Dict, List, Optional

from app.models import (
    Customer,
    Order,
    OrderStatus,
    ServiceType,
    Settlement,
    Worker,
    WorkerStatus,
)


class PetCarePlatform:
    """宠物上门服务核心业务逻辑（内存版）。"""

    def __init__(self, platform_fee_rate: float = 0.15) -> None:
        self.platform_fee_rate = platform_fee_rate
        self.workers: Dict[str, Worker] = {}
        self.customers: Dict[str, Customer] = {}
        self.orders: Dict[str, Order] = {}

    # ============ 人员认证 ============
    def register_worker(self, worker: Worker) -> None:
        self.workers[worker.worker_id] = worker

    def verify_worker(self, worker_id: str, approved: bool) -> Worker:
        worker = self._must_get_worker(worker_id)
        worker.status = WorkerStatus.VERIFIED if approved else WorkerStatus.REJECTED
        return worker

    # ============ 用户与订单 ============
    def register_customer(self, customer: Customer) -> None:
        self.customers[customer.customer_id] = customer

    def create_order(
        self,
        order_id: str,
        customer_id: str,
        service_type: ServiceType,
        service_address: tuple[float, float],
        amount: float,
    ) -> Order:
        if customer_id not in self.customers:
            raise ValueError("客户不存在")
        order = Order(
            order_id=order_id,
            customer_id=customer_id,
            service_type=service_type,
            service_address=service_address,
            amount=amount,
        )
        self.orders[order_id] = order
        return order

    # ============ 派单（距离 + 评分） ============
    def assign_order(self, order_id: str) -> Order:
        order = self._must_get_order(order_id)
        if order.status != OrderStatus.CREATED:
            raise ValueError("订单状态不允许分配")

        candidates = [w for w in self.workers.values() if w.status == WorkerStatus.VERIFIED]
        if not candidates:
            raise ValueError("暂无可分配认证人员")

        ranked = sorted(
            candidates,
            key=lambda w: self._dispatch_score(w, order.service_address),
            reverse=True,
        )
        best = ranked[0]

        order.assigned_worker_id = best.worker_id
        order.status = OrderStatus.ASSIGNED
        return order

    def _dispatch_score(self, worker: Worker, target: tuple[float, float]) -> float:
        """综合评分：70% 距离分 + 30% 评分分。"""
        distance_km = self._haversine_km(worker.location[0], worker.location[1], target[0], target[1])
        distance_score = 1 / (1 + distance_km)  # 越近越高
        rating_score = worker.rating / 5.0       # 0~1
        return distance_score * 0.7 + rating_score * 0.3

    # ============ 评分 ============
    def rate_worker(self, order_id: str, score: float) -> Worker:
        if not 1 <= score <= 5:
            raise ValueError("评分必须在 1~5 之间")
        order = self._must_get_order(order_id)
        if not order.assigned_worker_id:
            raise ValueError("订单未分配，无法评分")

        worker = self._must_get_worker(order.assigned_worker_id)
        total = worker.rating * worker.rating_count
        worker.rating_count += 1
        worker.rating = (total + score) / worker.rating_count
        return worker

    # ============ 结算 ============
    def settle_order(self, order_id: str) -> Settlement:
        order = self._must_get_order(order_id)
        if not order.assigned_worker_id:
            raise ValueError("订单未分配，无法结算")

        platform_fee = round(order.amount * self.platform_fee_rate, 2)
        worker_income = round(order.amount - platform_fee, 2)
        order.status = OrderStatus.SETTLED
        return Settlement(
            order_id=order.order_id,
            gross_amount=order.amount,
            platform_fee=platform_fee,
            worker_income=worker_income,
        )

    # ============ 实时导航（简化） ============
    def navigation(self, order_id: str) -> dict:
        """返回简化的实时导航信息：距离、预估时长、轨迹点。"""
        order = self._must_get_order(order_id)
        if not order.assigned_worker_id:
            raise ValueError("订单未分配，无法导航")

        worker = self._must_get_worker(order.assigned_worker_id)
        dist = self._haversine_km(
            worker.location[0], worker.location[1], order.service_address[0], order.service_address[1]
        )
        eta_min = max(1, int((dist / 25) * 60))  # 按市区平均 25km/h

        route = self._interpolate_route(worker.location, order.service_address, points=6)
        return {
            "order_id": order.order_id,
            "worker_id": worker.worker_id,
            "distance_km": round(dist, 2),
            "eta_min": eta_min,
            "route_points": route,
        }

    # ============ 工具方法 ============
    def snapshot(self) -> dict:
        return {
            "workers": [asdict(w) for w in self.workers.values()],
            "customers": [asdict(c) for c in self.customers.values()],
            "orders": [asdict(o) for o in self.orders.values()],
        }

    def _must_get_worker(self, worker_id: str) -> Worker:
        worker = self.workers.get(worker_id)
        if not worker:
            raise ValueError(f"人员不存在: {worker_id}")
        return worker

    def _must_get_order(self, order_id: str) -> Order:
        order = self.orders.get(order_id)
        if not order:
            raise ValueError(f"订单不存在: {order_id}")
        return order

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        d_lat = math.radians(lat2 - lat1)
        d_lon = math.radians(lon2 - lon1)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(d_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return r * c

    @staticmethod
    def _interpolate_route(start: tuple[float, float], end: tuple[float, float], points: int) -> List[dict]:
        if points < 2:
            return [{"lat": start[0], "lon": start[1]}, {"lat": end[0], "lon": end[1]}]

        steps = points - 1
        route = []
        for i in range(points):
            t = i / steps
            lat = start[0] + (end[0] - start[0]) * t
            lon = start[1] + (end[1] - start[1]) * t
            route.append({"lat": round(lat, 6), "lon": round(lon, 6)})
        return route
