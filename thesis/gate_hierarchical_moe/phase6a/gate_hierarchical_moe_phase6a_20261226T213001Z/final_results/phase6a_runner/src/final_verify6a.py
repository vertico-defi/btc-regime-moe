"""Recheck committed science, archive inventory, stage hashes and remote exports."""
import json
from pathlib import Path
import archive6a,design6a,publish6a,scheduler6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def run(guard):
 if guard() is not True:raise RuntimeError('verified resource guard required')
 design=design6a.verify(ROOT);dependencies={}
 for stage in scheduler6a.STAGES:
  if not scheduler6a.check(stage,design,dependencies):raise ValueError('missing verified stage '+stage)
  dependencies[stage]=scheduler6a.sha(ROOT/'receipts/stages'/f'{stage}.json')
 science=json.loads((ROOT/'SCIENCE_COMPLETE.json').read_text())
 if science.get('status')!='pass_phase6a_science' or science.get('design_sha256')!=design:raise ValueError('scientific completion missing')
 for name,digest in science['evidence_sha256'].items():
  if scheduler6a.sha(ROOT/name)!=digest:raise ValueError('scientific evidence changed '+name)
 archive=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text());path=ROOT/'review/accepted'/archive6a.NAME
 if archive.get('status')!='pass_independent_archive_verification' or archive.get('archive_sha256')!=scheduler6a.sha(path):raise ValueError('archive verification missing')
 import tempfile
 with tempfile.TemporaryDirectory(prefix='phase6a-final-audit-',dir=ROOT/'tmp') as td:archive6a.safe_extract(path,td)
 publications={}
 for stage in publish6a.STAGES:
  publish6a.publish(stage,guard)
  p=ROOT/'publication/receipts'/f'{stage}.json';publications[stage]={'receipt_sha256':scheduler6a.sha(p),'receipt':json.loads(p.read_text())}
 value={'status':'pass_independent_final_verification','design_sha256':design,'science_sha256':scheduler6a.sha(ROOT/'SCIENCE_COMPLETE.json'),'archive_sha256':archive['archive_sha256'],'archive_receipt_sha256':scheduler6a.sha(ROOT/'ARCHIVE_VERIFIED.json'),'stages':dependencies,'publications':publications}
 store6a.put_once(ROOT/'receipts/INDEPENDENT_FINAL_VERIFY.json',store6a.encode(value))
 terminal={'status':'PHASE6A_COMPLETE','independent_verification_sha256':scheduler6a.sha(ROOT/'receipts/INDEPENDENT_FINAL_VERIFY.json'),'design_sha256':design,'archive_sha256':archive['archive_sha256']};store6a.put_once(ROOT/'PHASE6A_COMPLETE.json',store6a.encode(terminal));return terminal
