import sys
sys.path.insert(0,'src')
import pandas as pd
from alignment import STEP_US,align_targets,valid_windows,split_masks

def test_exact_targets_and_gaps():
 f=pd.DataFrame({'decision_us':[0,STEP_US,2*STEP_US,4*STEP_US],'midpoint':[10.,11.,12.,14.],'gate_valid':[True]*4,'previous_price':[9.]*4,'previous_ambiguous':[False]*4,'next_price':[11.]*4,'next_us':[1,STEP_US+1,2*STEP_US+1,4*STEP_US+1],'next_ambiguous':[False,True,False,False]})
 a=align_targets(f);assert a.midpoint_target.iloc[0]==12 and pd.isna(a.midpoint_target.iloc[1]);assert not a.execution_valid.iloc[1];assert valid_windows(f.decision_us,[True]*4,2).tolist()==[False,True,True,False]
if __name__=='__main__':test_exact_targets_and_gaps();print('alignment and gap test passed')
