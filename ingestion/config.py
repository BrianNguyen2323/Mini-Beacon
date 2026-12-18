from pathlib import Path

LANDING_DIR = Path("data/landing")

# Source columns for each bronze table, matching the keys in the JSON files.
# The dictionary key is both the landing folder name and the table name.
TABLES = {
    "company_codes": ["company_code", "company_name", "currency"],
    "vendors": ["vendor_id", "vendor_name", "vendor_country",
                "vendor_payment_terms_days", "vendor_updated_at"],
    "invoices": ["invoice_id", "line_no", "vendor_id", "company_code", "invoice_date",
                 "due_date", "description", "amount", "currency", "updated_at"],
    "payments": ["payment_id", "invoice_id", "payment_date", "amount_paid", "currency"],
}

# Columns the loader adds to every row
METADATA = ["_source_file", "_batch_id"]