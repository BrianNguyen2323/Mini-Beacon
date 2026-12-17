import json
from collections import defaultdict
from dataclasses import dataclass,asdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from faker import Faker
from faker.providers import DynamicProvider

fake = Faker()
Faker.seed(0) # Defined seed to keep testing consistent

payment_terms_days_provider = DynamicProvider(
    provider_name="payment_terms_days",
    elements=[0, 15, 30, 45, 60, 90],
)
fake.add_provider(payment_terms_days_provider)

line_item_provider = DynamicProvider(
    provider_name="line_item",
    elements=[
    # Food and beverage supplies
    "Frozen beef patties (case)",
    "Frozen french fries (case)",
    "Hamburger buns (case)",
    "Cooking oil (35 lb jug)",
    "Shredded lettuce (case)",
    "Sliced cheese (case)",
    "Soft drink syrup (5 gal)",
    "Coffee beans (case)",
    # Packaging and disposables
    "Paper cups (case)",
    "Plastic lids (case)",
    "Napkins (case)",
    "Takeout bags (case)",
    "Burger wrappers (case)",
    "Straws (case)",
    # Cleaning and sanitation
    "Floor cleaner (4 gal)",
    "Sanitizer solution (case)",
    "Disposable gloves (case)",
    "Trash liners (case)",
    # Equipment and maintenance
    "Fryer repair service",
    "Grill maintenance service",
    "Refrigeration repair",
    "HVAC maintenance",
    "Replacement fryer basket",
    "POS terminal repair",
    # Services and fees
    "Delivery fee",
    "Fuel surcharge",
    "Pest control service",
    "Waste removal service",
    "Uniform cleaning service",
    "Equipment rental (monthly)",
    ],
)
fake.add_provider(line_item_provider)

@dataclass
class Vendor:
    vendor_id: str
    vendor_name: str
    vendor_country: str
    vendor_payment_terms_days: int
    vendor_updated_at: str
    
@dataclass
class Invoice:
    invoice_id: str
    line_no: int
    vendor_id: str
    company_code: str
    invoice_date: str
    due_date: str
    description: str
    amount: str
    currency: str
    updated_at: str
    
@dataclass
class Payment:
    payment_id: str
    invoice_id: str
    payment_date: str
    amount_paid: str
    currency: str
    
COMPANYS = {
    "1000" : "USD",
    "2000" : "EUR",
    "3000" : "CAD",
    "4000" : "CNY",
    "5000" : "JPY"
}

PAYMENT_TIMING_BUCKETS = {
        "early":     (-10, -1),
        "on_time":   (0, 0),
        "late":      (1, 15),
        "very_late": (16, 45),
}

WINDOW_START = date(2026, 12, 10)
EXTRACT_DATE = date(2026, 12, 14)

def write_jsonl(records, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        for record in records:
            json_line = json.dumps(asdict(record), default=str, ensure_ascii=False)
            file.write(json_line + "\n")

def generate_vendors(vendor_count):
    vendors = [] 
    for i in range(1, vendor_count + 1):
        vendor_name = fake.company()
        vendor_country = fake.country_code()    
        vendor_payment_terms_days = fake.payment_terms_days()
        vendor_updated_at = fake.date_between(start_date=date(2026, 1, 1), end_date=date(2026, 12, 1))
        
        vendors.append(Vendor(
            vendor_id=f"V{i:06d}",
            vendor_name=vendor_name,
            vendor_country=vendor_country,
            vendor_payment_terms_days=vendor_payment_terms_days,
            vendor_updated_at=vendor_updated_at
        ))
    return vendors


def generate_invoices(vendors, company_codes, invoice_count):
    invoices = []
    for i in range(1, invoice_count + 1):
        invoice_id = f"INV{i:07d}"
        curr_vendor = fake.random_element(vendors)
        company_code, company_currency = fake.random_element(elements=list(company_codes.items()))
        invoice_date = fake.date_between(start_date=date(2026, 1, 1), end_date=date(2026, 12, 14))
        due_date = invoice_date + timedelta(days=curr_vendor.vendor_payment_terms_days)
        
        line_count = fake.random_int(min=1, max=5)
        
        for line_no in range (1, line_count + 1):
            amount = fake.pydecimal(left_digits=3, right_digits=2, positive=True)
            description = fake.line_item()
        
            invoices.append(Invoice(
                invoice_id=invoice_id,
                line_no=line_no, 
                vendor_id=curr_vendor.vendor_id,
                company_code=company_code,
                invoice_date=invoice_date,
                due_date=due_date,
                description=description,
                amount=amount,
                currency=company_currency,
                updated_at=invoice_date
            ))
    return invoices

def generate_payments(invoices, PAYMENT_TIMING_BUCKETS):
    payments = []
    for invoice in invoices:

        status = fake.random.choices(["paid", "partial", "unpaid"], weights=[70, 15, 15])[0]                  # weighted pick: "paid", "partial", "unpaid"
        if status == "unpaid":
            continue                  # no payment row at all
        elif status == "partial":
            amount_paid = (invoice.amount * (Decimal(fake.random_int(10, 90)) / 100)).quantize(Decimal("0.01"))                    # one row, part of the amount
        else:
            amount_paid = invoice.amount                      # one row, full amount
        
        timing = fake.random.choices(list(PAYMENT_TIMING_BUCKETS), weights=[15, 40, 35, 10])[0]
        low, high = PAYMENT_TIMING_BUCKETS[timing]
        offset = fake.random_int(min=low, max=high)
        payment_date = invoice.due_date + timedelta(days=offset)
        payment_date = max(invoice.invoice_date, payment_date)

        invoice_id = invoice.invoice_id
        currency = invoice.currency
        
        payments.append(Payment(
            payment_id=f"PAY{len(payments) + 1:07d}",
            invoice_id=invoice_id,
            payment_date=payment_date,
            amount_paid=amount_paid,
            currency=currency
        ))
    return payments

def partition_by_date(records, get_date, window_start, extract_date):
    batches = defaultdict(list)
    for record in records:
        record_date = get_date(record)
        if record_date > extract_date:
            continue                                # hasn't happened yet: not in any extract
        if record_date < window_start:
            label = "initial"                       # history before the pipeline went live
        else:
            label = record_date.isoformat()         # e.g. "2026-12-10"
        batches[label].append(record)
    return batches

def main():
    vendors = generate_vendors(100)
    invoices = generate_invoices(vendors, COMPANYS, 3000)
    payments = generate_payments(invoices, PAYMENT_TIMING_BUCKETS)
    
    write_jsonl(vendors, "data/landing/vendors/vendors_initial.jsonl")

    invoice_batches = partition_by_date(invoices, lambda inv: inv.invoice_date, WINDOW_START, EXTRACT_DATE)
    for label, batch in invoice_batches.items():
        write_jsonl(batch, f"data/landing/invoices/invoices_{label}.jsonl")

    payment_batches = partition_by_date(payments, lambda p: p.payment_date, WINDOW_START, EXTRACT_DATE)
    for label, batch in payment_batches.items():
        write_jsonl(batch, f"data/landing/payments/payments_{label}.jsonl")
        
if __name__ == "__main__":
    main()