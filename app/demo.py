from pprint import pprint

from app.models import Customer, ServiceType, Worker
from app.services import PetCarePlatform


def run_demo() -> None:
    platform = PetCarePlatform(platform_fee_rate=0.12)

    platform.register_customer(Customer("c001", "小王", (31.2304, 121.4737)))

    platform.register_worker(Worker("w001", "张师傅", (31.2200, 121.4800), rating=4.7))
    platform.register_worker(Worker("w002", "李师傅", (31.2800, 121.4200), rating=4.9))
    platform.verify_worker("w001", approved=True)
    platform.verify_worker("w002", approved=True)

    order = platform.create_order(
        order_id="o1001",
        customer_id="c001",
        service_type=ServiceType.FEEDING,
        service_address=(31.2250, 121.4700),
        amount=168.0,
    )
    print("创建订单:", order)

    assigned = platform.assign_order("o1001")
    print("派单结果:", assigned)

    nav = platform.navigation("o1001")
    print("导航信息:")
    pprint(nav)

    rated = platform.rate_worker("o1001", 5)
    print("评分后人员信息:", rated)

    settlement = platform.settle_order("o1001")
    print("结算结果:", settlement)


if __name__ == "__main__":
    run_demo()
