import unittest
from decimal import Decimal,localcontext
class Exact(unittest.TestCase):
 def test_exact_lower(self):
  with localcontext() as c:
   c.prec=60;a=Decimal('10017');p=Decimal('9966.915');self.assertEqual(200*p,199*a)
if __name__=='__main__':unittest.main()
