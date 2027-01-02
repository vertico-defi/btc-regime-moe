# Local custody bindings

```diff
--- predecessor/cutover.py
+++ candidate/cutover.py
@@ -121,24 +121,24 @@
             current = sources()
             if current != p['sources']:
                 require(ongoing, "amended service is enrolled-recovery only")
-                path = STATE/'five-continuity-v3.cred'
+                path = STATE/'five-continuity-endpoint-v1.cred'
                 require(path.resolve()==path and path.stat().st_uid==os.getuid() and
                         not path.stat().st_mode & 0o077, "unsafe amendment credential")
                 envelope = path.read_bytes()
                 if getattr(self,'amendment_envelope',None) != envelope:
-                    plain = subprocess.run(['/usr/bin/systemd-creds','--user','--name=gate-five-continuity-v3',
+                    plain = subprocess.run(['/usr/bin/systemd-creds','--user','--name=gate-five-endpoint-ops-v1',
                         'decrypt','-','-'],input=envelope,capture_output=True,check=True,timeout=5).stdout
                     self.amendment = json.loads(plain)
                     self.amendment_envelope = envelope
                 amendment = self.amendment
-                require(amendment['purpose']=='approved-continuity-v3-enrolled-recovery' and
+                require(amendment['purpose']=='approved-endpoint-reliability-enrolled-recovery' and
                         amendment['predecessor']==self.fingerprint and amendment['uid']==os.getuid() and
                         amendment['issued']<=time.time()<=min(p['operate_until'],amendment['operate_until']),
                         "invalid amendment identity or expiry")
-                names = ('successor.py', 'cold_start.py', 'cutover.py', 'observed_loop.py', 'telemetry.py', 'receiver.py','guarded_loop.py','continuity.py','veto.py','shadow_swap.py')
+                names = ('successor.py', 'cold_start.py', 'cutover.py', 'observed_loop.py', 'telemetry.py', 'receiver.py','guarded_loop.py','continuity.py','veto.py','shadow_swap.py','endpoint_clock.py')
                 require(set(amendment['files'])==set(names) and all((HERE/n).resolve()==HERE/n and
                         sha(HERE/n)==amendment['files'][n] for n in names), "amendment source binding differs")
-                ops=HERE.parent/'operations_20270101_v3'
+                ops=HERE.parent/'operations_20270102_endpoint'
                 capture_paths=[ops/n for n in ('capture.py','bounded_tape.py','gate-five-capture.service','capture-sources.json')]
                 require({str(file):sha(file) for file in capture_paths}==amendment['capture_files'] and
                         amendment['generation']==sha(ROOT/'production/generation.json'),"capture release or generation differs")
--- predecessor/continuity.py
+++ candidate/continuity.py
@@ -3,7 +3,7 @@
 from pathlib import Path
 from features import Clock
 VERSION='bounded-causal-l1-v3'
-ROOT=Path(__file__).resolve().parents[1]/'operations_20270101_v3'
+ROOT=Path(__file__).resolve().parents[1]/'operations_20270102_endpoint'
 STORE=ROOT.parent/'operations_20270101/state'
 class Captures:
     def __init__(self,path=None):
```
