import unittest
from backend.project_finances import project_finances


class ProjectFinanceBreakdownTest(unittest.TestCase):
    def test_requested_example_and_voids(self):
        p = dict(id="p",clientId="c",changeOrders=[
            dict(status="Approved",amountCents=200000),
            dict(status="Draft",amountCents=500000)])
        data = dict(clients=[dict(id="c",expenses=[dict(projectId="p",amount=8000)])],
                    estimates=[dict(id="e",clientId="c",projectId="p",status="Accepted",
                                    items=[dict(qty=1,rate=15000)])],
                    invoices=[dict(id="i",clientId="c",projectId="p",schema=2,status="Sent",amount=12000,
                                   payments=[dict(amount=10000),dict(amount=300,voidedAt="2026-01-01")]),
                              dict(id="draft",clientId="c",projectId="p",schema=2,status="Draft",amount=700),
                              dict(id="cancelled",clientId="c",projectId="p",schema=2,status="Cancelled",amount=500)])
        r = project_finances(data,p)
        expected = dict(initialBudgetCents=1500000,approvedChangesCents=200000,budgetCents=1700000,
                        billedCents=1200000,receivedCents=1000000,unpaidInvoiceCents=200000,
                        unbilledCents=500000,outstandingContractCents=700000,actualCostCents=800000,
                        projectedProfitCents=900000,marginPercent=52.94,cashResultCents=200000)
        for k,v in expected.items():
            self.assertEqual(r[k],v,k)

    def test_zero_budget_and_overpayment(self):
        p=dict(id="p",clientId="c")
        data=dict(clients=[dict(id="c")],estimates=[],invoices=[
            dict(id="i",clientId="c",projectId="p",schema=2,status="Sent",amount=20,payments=[dict(amount=25)])])
        r=project_finances(data,p)
        self.assertIsNone(r["marginPercent"])
        self.assertEqual(r["overpaymentCents"],2500)
        self.assertEqual(r["overbilledCents"],2000)
        self.assertEqual(r["outstandingContractCents"],0)
