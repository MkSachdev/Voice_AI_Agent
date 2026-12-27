"""Mock data for the assignment. No real phone numbers or customer data are used."""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


SLOTS = [
    "09:00-10:00",
    "10:00-11:00",
    "11:00-12:00",
    "13:00-14:00",
    "14:00-15:00",
    "15:00-16:00",
]


def service_date() -> str:
    """Return tomorrow in the assignment's Indian timezone (override for reproducible demos)."""
    import os

    if os.getenv("TOMORROW_DATE"):
        return os.environ["TOMORROW_DATE"]
    return (datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)).isoformat()


def build_mock_data() -> dict:
    customers = [
        {"customer_id": "C001", "name": "Meena Sharma", "phone": "+91-90000-00001", "language": "en"},
        {"customer_id": "C002", "name": "Arjun Mehta", "phone": "+91-90000-00002", "language": "en"},
        {"customer_id": "C003", "name": "Sunita Rao", "phone": "+91-90000-00003", "language": "hi"},
        {"customer_id": "C004", "name": "Imran Khan", "phone": "+91-90000-00004", "language": "en"},
        {"customer_id": "C005", "name": "Priya Nair", "phone": "+91-90000-00005", "language": "en"},
        {"customer_id": "C006", "name": "Rohan Das", "phone": "+91-90000-00006", "language": "en"},
        {"customer_id": "C007", "name": "Kavita Joshi", "phone": "+91-90000-00007", "language": "hi"},
        {"customer_id": "C008", "name": "Amit Verma", "phone": "+91-90000-00008", "language": "en"},
        {"customer_id": "C009", "name": "Neha Kulkarni", "phone": "+91-90000-00009", "language": "en"},
        {"customer_id": "C010", "name": "Suresh Menon", "phone": "+91-90000-00010", "language": "en"},
        {"customer_id": "C011", "name": "Waiting Customer One", "phone": "+91-90000-00011", "language": "en"},
        {"customer_id": "C012", "name": "Waiting Customer Two", "phone": "+91-90000-00012", "language": "hi"},
        {"customer_id": "C013", "name": "Waiting Customer Three", "phone": "+91-90000-00013", "language": "en"},
        {"customer_id": "C014", "name": "Waiting Customer Four", "phone": "+91-90000-00014", "language": "en"},
    ]
    technicians = [
        {"technician_id": "T01", "name": "Ravi Kumar", "skills": ["AC", "refrigerator", "washing machine"]},
        {"technician_id": "T02", "name": "Neha Patil", "skills": ["AC", "microwave", "washing machine"]},
        {"technician_id": "T03", "name": "Vikram Singh", "skills": ["refrigerator", "washing machine", "microwave"]},
    ]
    visits = [
        {"visit_id": "V001", "customer_id": "C001", "technician_id": "T01", "scheduled_date": service_date(), "slot": "09:00-10:00", "appliance": "AC", "status": "booked"},
        {"visit_id": "V002", "customer_id": "C002", "technician_id": "T02", "scheduled_date": service_date(), "slot": "09:00-10:00", "appliance": "washing machine", "status": "booked"},
        {"visit_id": "V003", "customer_id": "C003", "technician_id": "T03", "scheduled_date": service_date(), "slot": "09:00-10:00", "appliance": "washing machine", "status": "booked"},
        {"visit_id": "V004", "customer_id": "C004", "technician_id": "T01", "scheduled_date": service_date(), "slot": "10:00-11:00", "appliance": "refrigerator", "status": "booked"},
        {"visit_id": "V005", "customer_id": "C005", "technician_id": "T02", "scheduled_date": service_date(), "slot": "10:00-11:00", "appliance": "refrigerator", "status": "booked"},
        {"visit_id": "V006", "customer_id": "C006", "technician_id": "T03", "scheduled_date": service_date(), "slot": "10:00-11:00", "appliance": "microwave", "status": "booked"},
        {"visit_id": "V007", "customer_id": "C007", "technician_id": "T01", "scheduled_date": service_date(), "slot": "11:00-12:00", "appliance": "AC", "status": "booked"},
        {"visit_id": "V008", "customer_id": "C008", "technician_id": "T02", "scheduled_date": service_date(), "slot": "11:00-12:00", "appliance": "washing machine", "status": "booked"},
        {"visit_id": "V009", "customer_id": "C009", "technician_id": "T03", "scheduled_date": service_date(), "slot": "11:00-12:00", "appliance": "refrigerator", "status": "booked"},
        {"visit_id": "V010", "customer_id": "C010", "technician_id": "T03", "scheduled_date": service_date(), "slot": "13:00-14:00", "appliance": "washing machine", "status": "booked"},
    ]
    waiting_list = [
        {"waitlist_id": "WL001", "customer_id": "C011", "appliance": "AC", "preferred_slot": "09:00-10:00", "status": "waiting"},
        {"waitlist_id": "WL002", "customer_id": "C012", "appliance": "refrigerator", "preferred_slot": "10:00-11:00", "status": "waiting"},
        {"waitlist_id": "WL003", "customer_id": "C013", "appliance": "washing machine", "preferred_slot": "09:00-10:00", "status": "waiting"},
        {"waitlist_id": "WL004", "customer_id": "C014", "appliance": "microwave", "preferred_slot": "14:00-15:00", "status": "waiting"},
    ]
    return {
        "service_date": service_date(),
        "slots": SLOTS,
        "customers": customers,
        "technicians": technicians,
        "visits": visits,
        "waiting_list": waiting_list,
    }


def customer_by_id(data: dict, customer_id: str) -> dict:
    return next(c for c in data["customers"] if c["customer_id"] == customer_id)


def visit_by_id(data: dict, visit_id: str) -> dict:
    return next(v for v in data["visits"] if v["visit_id"] == visit_id)
