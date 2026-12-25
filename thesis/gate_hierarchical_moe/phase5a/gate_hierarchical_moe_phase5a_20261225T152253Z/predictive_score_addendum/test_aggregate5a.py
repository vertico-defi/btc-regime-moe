"""Synthetic checks for the aggregate-only scoring addendum."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import aggregate5a as a

def main():
 assert a.mean([1.,2.,None])=={'mean':1.5,'valid':2,'undefined':1}
 rows=[{'fold':1,'condition':'X1','arm':'A','screen':'all','version':'raw','e':e,'g':g,'metric':float(e+g)} for e in range(3) for g in range(3)]
 out=a.reduce_rows(rows,('fold','condition','arm','screen','version'))
 assert len(out)==1 and out[0]['crossed_seed_pairs']==9 and out[0]['metrics']['metric']=={'mean':2.,'valid':9,'undefined':0}
 try:a.reduce_rows(rows[:-1],('fold','condition','arm','screen','version'))
 except ValueError:pass
 else:raise AssertionError('missing seed pair accepted')
 print('score aggregate synthetic checks PASS')
if __name__=='__main__':main()
