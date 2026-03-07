import unittest

from app.models import Customer, ServiceType, Worker, WorkerStatus
from app.services import PetCarePlatform


class TestPetCarePlatform(unittest.TestCase):
    def setUp(self) -> None:
        self.platform = PetCarePlatform(platform_fee_rate=0.1)
        self.platform.register_customer(Customer("c1", "客户A", (31.23, 121.47)))

    def test_worker_verification(self) -> None:
        self.platform.register_worker(Worker("w1", "师傅1", (31.22, 121.48)))
        worker = self.platform.verify_worker("w1", approved=True)
        self.assertEqual(worker.status, WorkerStatus.VERIFIED)

    def test_dispatch_prefers_distance_and_rating(self) -> None:
        # w1 更近但评分略低；w2 更远评分更高，综合分应偏向更近者
        self.platform.register_worker(Worker("w1", "近距离", (31.229, 121.472), rating=4.5))
        self.platform.register_worker(Worker("w2", "高评分远距离", (31.30, 121.35), rating=5.0))
        self.platform.verify_worker("w1", approved=True)
        self.platform.verify_worker("w2", approved=True)

        self.platform.create_order("o1", "c1", ServiceType.GROOMING, (31.228, 121.473), 200)
        order = self.platform.assign_order("o1")
        self.assertEqual(order.assigned_worker_id, "w1")

    def test_rating_and_settlement(self) -> None:
        self.platform.register_worker(Worker("w1", "师傅1", (31.229, 121.472), rating=4.0, rating_count=2))
        self.platform.verify_worker("w1", approved=True)

        self.platform.create_order("o2", "c1", ServiceType.FEEDING, (31.228, 121.473), 100)
        self.platform.assign_order("o2")

        worker = self.platform.rate_worker("o2", 5)
        self.assertAlmostEqual(worker.rating, (4.0 * 2 + 5) / 3)

        settlement = self.platform.settle_order("o2")
        self.assertEqual(settlement.platform_fee, 10)
        self.assertEqual(settlement.worker_income, 90)

    def test_navigation(self) -> None:
        self.platform.register_worker(Worker("w1", "师傅1", (31.20, 121.40), rating=4.6))
        self.platform.verify_worker("w1", approved=True)
        self.platform.create_order("o3", "c1", ServiceType.BOARDING, (31.23, 121.47), 120)
        self.platform.assign_order("o3")

        nav = self.platform.navigation("o3")
        self.assertEqual(nav["order_id"], "o3")
        self.assertGreaterEqual(nav["distance_km"], 0)
        self.assertEqual(len(nav["route_points"]), 6)


if __name__ == "__main__":
    unittest.main()
