from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from uuid import uuid4


class order_status(Enum):
    created = "created"
    accepted = "accepted"
    paid = "paid"
    completed = "completed"


@dataclass(frozen=True)
class money:
    amount: int

    def add(self, other):
        return money(self.amount + other.amount)


@dataclass(frozen=True)
class schedule:
    date_time: datetime


@dataclass
class customer:
    id: str
    name: str


@dataclass
class cleaner:
    id: str
    name: str
    is_available: bool = True


@dataclass
class cleaning_service:
    id: str
    name: str
    price: money


@dataclass
class order:
    id: str
    customer: customer
    cleaner: cleaner | None
    service: cleaning_service
    schedule: schedule
    total_price: money
    status: order_status = order_status.created

    def assign_cleaner(self, cleaner: cleaner):
        if not cleaner.is_available:
            raise Exception("cleaner tidak tersedia")

        self.cleaner = cleaner
        self.status = order_status.accepted
        cleaner.is_available = False

    def mark_as_paid(self):
        if self.status != order_status.accepted:
            raise Exception("order harus diterima cleaner terlebih dahulu")

        self.status = order_status.paid

    def mark_as_completed(self):
        if self.status != order_status.paid:
            raise Exception("order harus dibayar terlebih dahulu")

        self.status = order_status.completed
        self.cleaner.is_available = True


class order_repository:
    def __init__(self):
        self.orders = {}

    def save(self, order: order):
        self.orders[order.id] = order

    def find_all(self):
        return list(self.orders.values())

    def find_by_id(self, order_id: str):
        return self.orders.get(order_id)


class cleaner_repository:
    def __init__(self):
        self.cleaners = {}

    def save(self, cleaner: cleaner):
        self.cleaners[cleaner.id] = cleaner

    def find_available_cleaner(self):
        for cleaner in self.cleaners.values():
            if cleaner.is_available:
                return cleaner
        return None


class pricing_service:
    def calculate_total(self, service: cleaning_service):
        admin_fee = money(5000)
        return service.price.add(admin_fee)


class order_application_service:
    def __init__(self, order_repo, cleaner_repo, pricing_service):
        self.order_repo = order_repo
        self.cleaner_repo = cleaner_repo
        self.pricing_service = pricing_service

    def create_order(self, customer, service, schedule):
        total_price = self.pricing_service.calculate_total(service)

        new_order = order(
            id=str(uuid4()),
            customer=customer,
            cleaner=None,
            service=service,
            schedule=schedule,
            total_price=total_price
        )

        self.order_repo.save(new_order)
        return new_order

    def cleaner_accept_order(self, order_id):
        order = self.order_repo.find_by_id(order_id)
        cleaner = self.cleaner_repo.find_available_cleaner()

        if order is None:
            raise Exception("order tidak ditemukan")

        if cleaner is None:
            raise Exception("tidak ada cleaner tersedia")

        order.assign_cleaner(cleaner)
        self.order_repo.save(order)
        return order

    def process_payment(self, order_id):
        order = self.order_repo.find_by_id(order_id)

        if order is None:
            raise Exception("order tidak ditemukan")

        order.mark_as_paid()
        self.order_repo.save(order)
        return order

    def complete_order(self, order_id):
        order = self.order_repo.find_by_id(order_id)

        if order is None:
            raise Exception("order tidak ditemukan")

        order.mark_as_completed()
        self.order_repo.save(order)
        return order


class admin_application_service:
    def __init__(self, order_repo):
        self.order_repo = order_repo

    def monitor_orders(self):
        return self.order_repo.find_all()


def show_services(services):
    print("\ndaftar layanan:")
    for index, service in enumerate(services, start=1):
        print(f"{index}. {service.name} - Rp.{service.price.amount}")


def show_orders(orders):
    print("\ndaftar order:")
    if not orders:
        print("belum ada order")
        return

    for order_data in orders:
        cleaner_name = order_data.cleaner.name if order_data.cleaner else "-"
        print("-" * 40)
        print("order id:", order_data.id)
        print("customer:", order_data.customer.name)
        print("cleaner:", cleaner_name)
        print("layanan:", order_data.service.name)
        print("jadwal:", order_data.schedule.date_time)
        print("total:", order_data.total_price.amount)
        print("status:", order_data.status.value)


order_repo = order_repository()
cleaner_repo = cleaner_repository()
pricing = pricing_service()

order_app = order_application_service(order_repo, cleaner_repo, pricing)
admin_app = admin_application_service(order_repo)

customer_1 = customer("c001", "andra")

cleaner_repo.save(cleaner("cl001", "budi"))
cleaner_repo.save(cleaner("cl002", "sinta"))

services = [
    cleaning_service("s001", "bersih kamar kost", money(50000)),
    cleaning_service("s002", "bersih kamar mandi", money(35000)),
    cleaning_service("s003", "bersih seluruh kost", money(100000))
]

while True:
    print("\n=== aplikasi layanan kebersihan kost ===")
    print("1. buat order")
    print("2. cleaner terima order")
    print("3. proses pembayaran")
    print("4. selesaikan order")
    print("5. admin monitor order")
    print("0. keluar")

    choice = input("pilih menu: ")

    if choice == "1":
        show_services(services)

        service_choice = int(input("pilih layanan: "))
        selected_service = services[service_choice - 1]

        date_input = input("masukkan jadwal (yyyy-mm-dd hh:mm): ")
        booking_schedule = schedule(datetime.strptime(date_input, "%Y-%m-%d %H:%M"))

        created_order = order_app.create_order(
            customer_1,
            selected_service,
            booking_schedule
        )

        print("\norder berhasil dibuat")
        print("order id:", created_order.id)
        print("status:", created_order.status.value)
        print("total:", created_order.total_price.amount)

    elif choice == "2":
        order_id = input("masukkan order id: ")
        accepted_order = order_app.cleaner_accept_order(order_id)

        print("\norder diterima cleaner")
        print("cleaner:", accepted_order.cleaner.name)
        print("status:", accepted_order.status.value)

    elif choice == "3":
        order_id = input("masukkan order id: ")
        paid_order = order_app.process_payment(order_id)

        print("\npembayaran berhasil")
        print("status:", paid_order.status.value)

    elif choice == "4":
        order_id = input("masukkan order id: ")
        completed_order = order_app.complete_order(order_id)

        print("\norder selesai")
        print("status:", completed_order.status.value)

    elif choice == "5":
        show_orders(admin_app.monitor_orders())

    elif choice == "0":
        print("program selesai")
        break

    else:
        print("menu tidak valid")