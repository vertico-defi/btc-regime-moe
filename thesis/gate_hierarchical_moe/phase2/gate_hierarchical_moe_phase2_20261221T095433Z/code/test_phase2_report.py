import unittest
import numpy as np,pandas as pd
from phase2_report import fmt,latextable,plots
class ReportTest(unittest.TestCase):
 def test_latex_table_and_undefined(self):
  self.assertEqual(fmt(np.nan),'undefined');s=latextable('T',['A','B'],[['x_y','2']]);self.assertIn(r'\toprule',s);self.assertIn(r'x\_y',s)
 def test_native_plots(self):
  rows=[];entry=[]
  for arm in ('T','M','F','K','A','N','A0','N0','U'):
   for seed in (42,43,44):
    for day in (1,2):rows.append({'day':day,'arm':arm,'seed':seed,'return':.001})
    entry.append({'arm':arm,'group':-1,'hit_log_growth':.01,'timeout_log_growth':-.005,'gap_log_growth':0})
  detail=pd.DataFrame([{'contrast':'N-A','seed':'mean','period':str(y),'estimate':.1} for y in (2023,2024,2025)]);a,b,c=plots(pd.DataFrame(rows),detail,pd.DataFrame(entry));self.assertIn(r'\addplot',a);self.assertIn('N minus A',b);self.assertIn('expiry',c)
if __name__=='__main__':unittest.main()
