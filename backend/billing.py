"""Estimate billing limits; draft invoices reserve part of the estimate too."""
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from .api_common import find_record
from .history import HistoryConflict, cents, legacy_receipt_cents


def quantity(value):
    if value is None or value == "":
        return Fraction(0)
    number = Decimal(str(value))
    if not number.is_finite() or abs(number.adjusted()) > 100 or len(number.as_tuple().digits) > 100:
        raise ValueError("Unsupported pricing value")
    return Fraction(number)


def estimate_cents(estimate):
    try:
        total = sum((quantity(item.get("qty")) * quantity(item.get("rate"))
                     for item in estimate["items"]), Fraction(0))
        hidden = estimate.get("hiddenFields", [])
        material_mode = estimate.get("materialsMode", "priced")
        if material_mode not in ("priced", "included", "excluded"):
            raise ValueError("Invalid materials mode")
        if material_mode == "priced" and "materials" not in hidden:
            markup = quantity(estimate.get("markup")) if "markup" not in hidden else 0
            total += quantity(estimate.get("materials")) * (1 + Fraction(markup,100))
        if "discount" not in hidden:
            total -= quantity(estimate.get("discount"))
        total += sum(quantity(charge.get("amount")) for charge in estimate.get("charges", []))
        if total < 0 or total > Fraction(9007199254740991,100):
            raise ValueError("Estimate total outside supported range")
        scaled = total*100 + Fraction(1,2)
        return scaled.numerator // scaled.denominator
    except (InvalidOperation, AttributeError, KeyError, TypeError) as exc:
        raise ValueError("Invalid estimate pricing") from exc


def billing_capacity(estimate, invoices):
    total = estimate_cents(estimate)
    billed = 0
    for invoice in invoices:
        if invoice.get("estimateId") is None or str(invoice["estimateId"]) != str(estimate["id"]):
            continue
        amount = cents(invoice.get("amount")) if invoice.get("schema")==2 else legacy_receipt_cents(invoice)
        if amount < 0:
            raise HistoryConflict("Invalid historical invoice")
        billed += amount
    return {"estimateCents":total, "billedCents":billed, "availableCents":max(0,total-billed)}


def estimate_client(clients, estimate):
    if estimate.get("clientId") not in (None, ""):
        return find_record(clients,str(estimate["clientId"]),"Estimate client")

    def normalized(value):
        return str(value or "").strip().lower()

    name = normalized(estimate.get("client"))
    if not name:
        return {"id":""}
    matches = [client for client in clients if normalized(client.get("name")) == name]
    address = normalized(estimate.get("address"))
    exact = [client for client in matches if normalized(client.get("address")) == address]
    if len(exact) == 1:
        return exact[0]
    if len(matches) == 1:
        return matches[0]
    return {"id":""}
