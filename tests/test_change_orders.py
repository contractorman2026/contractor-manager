import copy, tempfile, pathlib, unittest
from backend.storage import Store, validate
class ChangeOrderTests(unittest.TestCase):
 def test_roundtrip_and_caps(self):
  order={'id':'co','number':'CO-0001','amountCents':200000,'description':'Extra framing','status':'Approved'}
  data={'clients':[{'id':'c'}],'estimates':[],'invoices':[],'prices':[],'projects':[{'id':'p','clientId':'c','changeOrders':[order]}]}
  inv={'id':'i','schema':2,'clientId':'c','projectId':'p','changeOrderId':'co','amount':1200,'payments':[]}
  data['invoices']=[inv];validate(data)
  for change in [{'amount':2001},{'projectId':'other'},{'clientId':'other'},{'estimateId':'e'},{'changeOrderId':'missing'}]:
   bad=copy.deepcopy(data);bad['invoices'][0].update(change)
   with self.assertRaises(ValueError):validate(bad)
  bad=copy.deepcopy(data);bad['invoices'].append(dict(inv,id='i2',amount=900))
  with self.assertRaises(ValueError):validate(bad)
  bad=copy.deepcopy(data);bad['projects'][0]['changeOrders'][0]['status']='Draft'
  with self.assertRaises(ValueError):validate(bad)
  with tempfile.TemporaryDirectory() as tmp:
   path=pathlib.Path(tmp)/'db';Store(path).save(0,data);self.assertEqual(Store(path).read()['data'],data)
