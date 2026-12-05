import unittest
from app import Store
class Tests(unittest.TestCase):
    def setUp(self): self.s=Store(':memory:'); self.v=['Daniel','Bengaluru','Grace','Mysuru','570001','2','Express']
    def tearDown(self): self.s.db.close()
    def test_crud(self):
        k=self.s.book(self.v); self.assertEqual(self.s.rows()[0]['cost'],210); self.v[5]='3'; self.s.edit(k,self.v); self.assertEqual(self.s.rows()[0]['cost'],290); self.s.status(k,'Delivered','Mysuru'); self.assertEqual(len(self.s.history(k)),2); self.assertEqual(self.s.rows(k)[0]['current_status'],'Delivered'); self.s.delete(k); self.assertFalse(self.s.rows()); self.assertFalse(self.s.history(k))
    def test_invalid(self):
        for i,x in [(0,''),(4,'123'),(5,'nan'),(5,'0'),(5,'101'),(6,'Other')]:
            v=self.v.copy(); v[i]=x
            with self.assertRaises(ValueError): self.s.book(v)
    def test_hubs(self):
        self.s.hub('Bengaluru','560001'); k=self.s.hubs()[0]['hub_id']; self.s.hub('Mysuru','570001',k); self.assertEqual(self.s.hubs()[0]['city'],'Mysuru'); self.s.remove_hub(k); self.assertFalse(self.s.hubs())
    def test_sql(self):
        self.v[0]="O'Connor"; self.s.book(self.v); self.assertEqual(self.s.rows("O'Connor")[0]['sender_name'],"O'Connor")
if __name__=='__main__': unittest.main()
