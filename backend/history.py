"""Rules for replacing an owner's workspace while preserving recorded history."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from math import floor, isfinite


class HistoryConflict(ValueError):
    pass


LEGACY_BRAND = {
    "name": "Fox-Fix Remodel and Repair LLC", "license": "PA201015",
    "website": "foxfixremodel.com", "color": "#e77827", "documentLanguage": "en",
}


def same_json(left, right):
    # JSON numbers can round-trip through a browser as ints. Booleans are distinct.
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same_json(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(map(same_json, left, right))
    return left == right and isinstance(left, bool) == isinstance(right, bool)


def by_id(rows):
    result = defaultdict(list)
    for row in rows:
        key = row.get("id")
        if key is not None and type(key) not in (str, int):
            raise ValueError("Invalid document ID")
        result[key].append(row)
    return result


def protected_invoice(row):
    return bool(row.get("payments")) or (row.get("schema") != 2 and row.get("status") == "Paid")


def has_active_receipts(row):
    if row.get("schema") != 2:
        return protected_invoice(row)
    payments = row.get("payments", [])
    return not isinstance(payments, list) or any(
        not isinstance(payment, dict) or not payment.get("voidedAt") for payment in payments)


def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not 0 < amount <= Decimal("90071992547409.91"):
            raise ValueError
        # Compare to the exact two-decimal representation before converting.
        if amount != amount.quantize(Decimal("0.01")):
            raise ValueError
        return int(amount * 100)
    except (ValueError, InvalidOperation):
        raise HistoryConflict("invalid_payment") from None


def check_balance(payments, amount):
    if not isinstance(payments, list) or any(not isinstance(p, dict) for p in payments):
        raise HistoryConflict("invalid_payment")
    if sum(cents(p.get("amount")) for p in payments if not p.get("voidedAt")) > cents(amount):
        raise HistoryConflict("invalid_payment")


def validate_appended_payments(old, new, void_index=None):
    before = old.get("payments", [])
    after = new.get("payments", [])
    if same_json(before, after):
        return
    if not isinstance(before, list) or not isinstance(after, list):
        raise HistoryConflict("payment_history")
    if void_index is not None and 0 <= void_index < min(len(before), len(after)):
        original, changed = before[void_index], after[void_index]
        if (isinstance(original, dict) and isinstance(changed, dict)
                and "voidedAt" not in original and changed.get("voidedAt")):
            before = before.copy()
            before[void_index] = {**original, "voidedAt": changed["voidedAt"]}
    if not same_json(before, after[:len(before)]):
        raise HistoryConflict("payment_history")
    for index, payment in enumerate(after[len(before):], start=len(before)):
        if not isinstance(payment, dict) or "voidedAt" in payment:
            raise HistoryConflict("invalid_payment")
        if not old and index == 0 and payment.get("method") == "Legacy" and payment.get("date") == "":
            continue  # Receipt from the historical paid-invoice conversion.
        try:
            if date.fromisoformat(payment["date"]).isoformat() != payment["date"]:
                raise ValueError
        except (TypeError, ValueError, KeyError):
            raise HistoryConflict("invalid_payment") from None
    check_balance(after, new.get("amount"))


def legacy_receipt_cents(invoice):
    # Match invoiceAmount/sum in the shipped UI, including its binary64 rounding.
    def number(value):
        result = float(value or 0)
        if not isfinite(result):
            raise ValueError
        return result

    try:
        hidden = invoice.get("hiddenFields", [])
        total = 0.0
        for item in invoice["items"]:
            total += number(item.get("qty")) * number(item.get("rate"))
        if "materials" not in hidden:
            markup = 0 if "markup" in hidden else number(invoice.get("markup"))
            total += number(invoice.get("materials")) * (1 + markup / 100)
        if "discount" not in hidden:
            total -= number(invoice.get("discount"))
        charges = 0.0
        for charge in invoice.get("charges", []):
            charges += number(charge.get("amount"))
        total += charges
        scaled = total * 100
        whole = floor(scaled)
        return whole + (scaled - whole >= 0.5)
    except (ValueError, OverflowError, KeyError, TypeError, AttributeError):
        raise HistoryConflict("payment_history") from None


def approved_changes(workspace):
    return {
        order["id"]: [project.get("id"), project.get("clientId"), order]
        for project in workspace.get("projects", [])
        for order in project.get("changeOrders", [])
        if order.get("status") == "Approved"
    }


def validate_history(previous, incoming, *, payment_void=None, reopen_change_order=None, delete_approved_change_order=None):
    removed_estimates = ({str(e["id"]) for e in previous.get("estimates",[]) if e.get("id") is not None}
                         - {str(e["id"]) for e in incoming.get("estimates",[]) if e.get("id") is not None})
    if removed_estimates and any(row.get("estimateId") not in (None,"") and str(row["estimateId"]) in removed_estimates
                                 for collection in ("invoices","contracts") for row in incoming.get(collection,[])):
        raise HistoryConflict("linked_estimate")
    approved = approved_changes(previous)
    history_before = previous.get("changeOrderHistory", [])
    history_after = incoming.get("changeOrderHistory", [])
    expected_history = list(history_before)
    if reopen_change_order is not None and delete_approved_change_order is not None:
        raise HistoryConflict("approved_change_order")
    changed_order = reopen_change_order if reopen_change_order is not None else delete_approved_change_order
    if changed_order is not None:
        original = approved.get(changed_order)
        if original is None or any(str(x.get("changeOrderId"))==changed_order
            for x in previous.get("invoices",[])+previous.get("archivedInvoices",[])):
            raise HistoryConflict("approved_change_order")
        expected_history.append(dict(projectId=original[0],clientId=original[1],order=original[2]))
        candidates = [(p.get("id"), p.get("clientId"), o) for p in incoming.get("projects",[])
                      for o in p.get("changeOrders",[]) if o.get("id")==changed_order]
        if delete_approved_change_order is not None:
            if candidates:
                raise HistoryConflict("approved_change_order")
        else:
            replacement = {**original[2],"status":"Draft"}
            replacement.pop("approvedDate",None)
            if len(candidates)!=1 or not same_json(list(candidates[0]),[original[0],original[1],replacement]):
                raise HistoryConflict("approved_change_order")
    if not same_json(expected_history,history_after):
        raise HistoryConflict("approved_change_order_history")
    if approved:
        current = approved_changes(incoming)
        for order_id, original in approved.items():
            if order_id!=changed_order and not same_json(original, current.get(order_id)):
                raise HistoryConflict("approved_change_order")

    bootstrap = not previous.get("company") and bool(incoming.get("company"))
    archived_before = previous.get("archivedInvoices", [])
    archived_after = incoming.get("archivedInvoices", [])
    if (not isinstance(archived_after, list) or any(not isinstance(row, dict) for row in archived_after)
            or not same_json(archived_before, archived_after[:len(archived_before)])):
        raise HistoryConflict("payment_history")
    newly_archived = by_id(archived_after[len(archived_before):])
    archived_ids = by_id(archived_after)
    for collection in ("contracts", "invoices"):
        before = by_id(previous.get(collection, []))
        after = by_id(incoming.get(collection, []))
        if collection == "invoices":
            if archived_ids.keys() & after.keys():
                raise HistoryConflict("payment_history")
            for key, archived in newly_archived.items():
                if (key in after or len(archived) != 1 or not same_json(before.get(key), archived)
                        or not protected_invoice(archived[0]) or has_active_receipts(archived[0])):
                    raise HistoryConflict("payment_history")
        for key in before.keys() | after.keys():
            records = before.get(key, [])
            matches = after.get(key, [])
            if collection == "contracts":
                protected = any(row.get("status") == "Signed" for row in records + matches)
                code = "signed_contract"
            else:
                protected = any(map(protected_invoice, records + matches))
                code = "payment_history"
            if not protected or same_json(records, matches):
                continue
            if collection == "invoices" and not matches and key in newly_archived:
                continue
            if len(matches) != 1 or len(records) > 1:
                raise HistoryConflict(code)
            old = records[0] if records else {}
            new = matches[0]
            if bootstrap and not old.get("companySnapshot") and new.get("companySnapshot") == LEGACY_BRAND:
                old = {**old, "companySnapshot": LEGACY_BRAND}
            if collection == "contracts":
                if old.get("status") == "Signed" and not same_json(old, new):
                    raise HistoryConflict(code)
                continue
            if protected_invoice(old) and old.get("schema") != 2:
                # A legacy receipt is derived from the invoice rather than a payment row.
                if new.get("schema") == 2 and old.get("status") == "Paid" and not old.get("payments"):
                    payments = new.get("payments")
                    if not isinstance(payments, list) or not payments or not isinstance(payments[0], dict):
                        raise HistoryConflict(code)
                    receipt = payments[0]
                    if (receipt.get("date") != "" or receipt.get("method") != "Legacy"
                            or cents(receipt.get("amount")) != legacy_receipt_cents(old)):
                        raise HistoryConflict(code)
                    validate_appended_payments({}, new)
                    continue
                links = {"clientId", "projectId"}
                if not same_json({k: v for k, v in old.items() if k not in links},
                                 {k: v for k, v in new.items() if k not in links}):
                    raise HistoryConflict(code)
            elif new.get("schema") == 2:
                void_index = payment_void[1] if payment_void and payment_void[0] == str(key) else None
                validate_appended_payments(old, new, void_index)
                if old.get("payments") and not same_json(new.get("amount"), old.get("amount")):
                    check_balance(new["payments"], new.get("amount"))
            elif protected_invoice(old):
                raise HistoryConflict(code)
