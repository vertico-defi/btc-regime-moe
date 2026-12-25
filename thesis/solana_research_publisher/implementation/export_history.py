#!/usr/bin/env python3
"""Export finalized local aggregate history for periodic static publication."""
import argparse
import hashlib
import json
from pathlib import Path
from codec import encode

def export(source, output):
    seen={}
    for line in Path(source).read_text().splitlines():
        item=json.loads(line); b=encode(item['snapshot']); h=hashlib.sha256(b).hexdigest()
        if h != item['hash']: raise ValueError('history hash mismatch')
        seq=int(item['sequence'])
        if seq in seen and seen[seq]['hash'] != h: raise ValueError('conflicting sequence: Devnet reset requires separate epoch')
        signature=item.get('commit_signature')
        previous=seen.get(seq)
        if previous and previous['signature'] and signature and previous['signature'] != signature:
            raise ValueError('conflicting transaction signatures')
        seen[seq]={'sequence':str(seq),'hash':h,'payload':b.hex(),
                   'signature':signature or (previous and previous['signature']),
                   'finalized_slot':item.get('finalized_slot') or (previous and previous['finalized_slot'])}
    out={'schema':1,'experiment':'gate-moe-forward','observations':[seen[k] for k in sorted(seen)]}
    Path(output).write_text(json.dumps(out,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('history');p.add_argument('output');a=p.parse_args();export(a.history,a.output)
