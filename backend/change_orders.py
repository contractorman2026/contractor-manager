"""Validate project-scoped changes and linked invoices without modifying legacy records."""
from decimal import Decimal, InvalidOperation

def validate_changes(data):
    orders={}; billed={}
    for p in data.get('projects',[]):
        rows=p.get('changeOrders',[])
        if not isinstance(rows,list):raise ValueError('Invalid change orders')
        for o in rows:
            if not isinstance(o,dict):raise ValueError('Invalid change order')
            oid=o.get('id'); amount=o.get('amountCents')
            if not isinstance(oid,str) or not oid or oid in orders or type(amount) is not int or not 0<amount<=9007199254740991 or o.get('status') not in ('Draft','Sent','Approved','Declined') or not isinstance(o.get('description'),str) or not o['description'].strip():raise ValueError('Invalid change order')
            orders[oid]=(p,o)
    for inv in data.get('invoices',[]):
        oid=inv.get('changeOrderId')
        if not oid:continue
        if not isinstance(oid,str) or oid not in orders:raise ValueError('Missing change order')
        p,o=orders[oid]
        if o['status']!='Approved' or inv.get('projectId')!=p.get('id') or inv.get('clientId')!=p.get('clientId') or inv.get('estimateId') or inv.get('schema')!=2:raise ValueError('Invalid change order invoice')
        try:
            amount=Decimal(str(inv.get('amount')))*100
            if not amount.is_finite() or amount<=0 or amount!=amount.to_integral_value():raise ValueError('Invalid invoice amount')
            billed[oid]=billed.get(oid,0)+int(amount)
        except (InvalidOperation,TypeError):raise ValueError('Invalid invoice amount')
        if billed[oid]>o['amountCents']:raise ValueError('Change order overbilled')
