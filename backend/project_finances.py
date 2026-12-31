"""Calculate project balances from one company's revisioned workspace."""
from collections import defaultdict

from .billing import estimate_cents, estimate_client
from .history import cents
from .payments_api import payment_summary


def project_finances(data, project):
    pid, cid = project["id"], project["clientId"]
    clients = data["clients"]
    estimates = {}
    for estimate in data["estimates"]:
        key = estimate.get("id")
        if key in estimates:
            raise ValueError("Ambiguous estimate ID")
        estimates[key] = estimate

    def belongs(document, *, contract=False):
        source = estimates.get(document.get("estimateId")) if document.get("estimateId") else None
        if ((source or {}).get("projectId") or document.get("projectId")) != pid:
            return False
        if contract or document.get("clientId"):
            return document.get("clientId") == cid
        return estimate_client(clients,source or document)["id"] == cid

    signed = defaultdict(list)
    for contract in data.get("contracts", []):
        if contract.get("status") == "Signed" and belongs(contract,contract=True):
            signed[contract.get("estimateId")].append(contract)

    approved_changes = sum(o["amountCents"] for o in project.get("changeOrders",[]) if o["status"]=="Approved")
    budget = 0
    conflict = False
    for estimate in estimates.values():
        if not belongs(estimate):
            continue
        contracts = signed.pop(estimate["id"],[])
        if len(contracts)==1:
            budget += cents(contracts[0]["amount"])
        else:
            conflict |= len(contracts)>1
            if estimate.get("status")=="Accepted":
                budget += estimate_cents(estimate)
    budget += sum(cents(c["amount"]) for contracts in signed.values() for c in contracts)

    initial_budget = budget
    budget += approved_changes
    received = billed = unpaid = 0
    for invoice in data["invoices"]:
        if belongs(invoice):
            totals = payment_summary(invoice)
            received += totals["receivedCents"]
            if invoice.get("status") not in ("Draft", "Cancelled", "Void"):
                billed += totals["invoiceCents"]
                unpaid += max(0,totals["outstandingCents"])

    cost = sum(cents(x["amount"]) for client in clients if client.get("id")==cid
               for x in client.get("expenses",[]) if x.get("projectId")==pid)
    return dict(initialBudgetCents=initial_budget, approvedChangesCents=approved_changes,
                budgetCents=budget,receivedCents=received,billedCents=billed,
                projectedProfitCents=budget-cost, marginPercent=round((budget-cost)*100/budget,2) if budget else None,
                overpaymentCents=max(0,received-budget), overbilledCents=max(0,billed-budget),
                outstandingContractCents=max(0,budget-received),unpaidInvoiceCents=unpaid,
                unbilledCents=max(0,budget-billed),actualCostCents=cost,
                cashResultCents=received-cost,contractConflict=conflict)


def project_invoice_capacity(data, document, exclude_id=None):
    """Overall issued-invoice capacity in addition to each source's limit.

    A project with no accepted budget can still contain standalone bills; those
    remain visible as unbudgeted/overbilled. Draft invoices do not consume this
    issued balance (source-specific reservations still apply).
    """
    source=next((e for e in data.get("estimates",[]) if document.get("estimateId") and e.get("id")==document["estimateId"]),None)
    pid=(source or {}).get("projectId") or document.get("projectId")
    project=next((p for p in data.get("projects",[]) if p.get("id")==pid),None)
    if project is None:
        return None
    scoped=dict(data,invoices=[i for i in data["invoices"] if exclude_id is None or i.get("id")!=exclude_id])
    totals=project_finances(scoped,project)
    return totals["unbilledCents"] if totals["budgetCents"]>0 else None
