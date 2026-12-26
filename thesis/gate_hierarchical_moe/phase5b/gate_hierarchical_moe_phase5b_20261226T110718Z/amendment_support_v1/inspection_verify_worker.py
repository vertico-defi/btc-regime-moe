"""Independently compare one inspected row with immutable saved arrays."""
import json,sys
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import numpy as np
import context5b, fit_stage5b, store5b

def main():
    ctx=context5b.Context(); fits=fit_stage5b.FitStages(ROOT,ctx.guard); fits._verify_design(); design=fits.design_sha
    raw=(HERE/'additive_inspection.log').read_text(); start=raw.find('{')
    if start<0: raise ValueError('inspector returned no JSON')
    output,_=json.JSONDecoder().raw_decode(raw[start:])
    if output['design_sha256']!=design or output['key']!='fold1_e42_E1_p20' or output['count']!=1 or len(output['rows'])!=1: raise ValueError('inspection identity')
    row=output['rows'][0]; ms=int(datetime.fromisoformat(row['utc']).timestamp()*1000)
    if ms>=1767225600000: raise ValueError('reserved observation')
    folder=ROOT/'forecasts/fold1_e42'; binding=json.loads((folder/'binding.json').read_text())
    forecast=store5b.verify_arrays(folder,'evaluation_forecast','fold1_e42',binding)
    account_folder=ROOT/'accounts/fold1_e42_E1_p20'; ab=json.loads((account_folder/'binding.json').read_text())
    account=store5b.verify_arrays(account_folder,'annual_account','fold1_e42_E1_p20',ab)
    if forecast is None or account is None or binding['design_sha256']!=design or ab['design_sha256']!=design: raise ValueError('inspection inputs unverified')
    i=int(np.searchsorted(forecast['timestamp'],ms))
    if int(forecast['timestamp'][i])!=ms or not np.array_equal(forecast['signals'][i],row['signals']) or not np.array_equal(forecast['experts'][i],row['expert_probabilities']): raise ValueError('inspection forecast mismatch')
    if float(forecast['breakout'][i])!=row['breakout_probability'] or int(account['calls'][i])!=row['portfolio']['call'] or bool(account['orders'][i])!=row['portfolio']['order'] or float(account['equity'][i])!=row['portfolio']['equity']: raise ValueError('inspection account mismatch')
    tr=account['trades']; match=np.flatnonzero(tr['index']==i)
    if len(match)!=1 or row['trade'] is None or int(tr[match[0]]['side'])!=row['trade']['side'] or float(tr[match[0]]['ret'])!=row['trade']['gross_return']: raise ValueError('inspection trade mismatch')
    receipt={'status':'pass_additive_production_inspector','count':1,'event':'entry','design_sha256':design,'log_sha256':fit_stage5b.bytes_sha(HERE/'additive_inspection.log'),'forecast_commit_sha256':fit_stage5b.bytes_sha(folder/'COMMIT.json'),'account_commit_sha256':fit_stage5b.bytes_sha(account_folder/'COMMIT.json'),'limits':'Original frozen launch.sh inspect remains broken; no claim that its required acceptance has passed.'}
    store5b.put_once(HERE/'INSPECTION_ADDENDUM_VERIFIED.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(receipt,sort_keys=True),flush=True)

if __name__=='__main__':main()
