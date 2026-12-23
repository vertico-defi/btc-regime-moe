"""Build the small continuation zipapp from reviewed text sources only."""
from pathlib import Path
import json
import zipfile
import argparse

from install_resume import FILES, sha, unpack

def build(path):
    directory=Path(__file__).resolve().parent
    data={name:(directory/name).read_bytes() for name in FILES}
    payload={**data,"__main__.py":data["install_resume.py"],
             "files.json":json.dumps({k:sha(v) for k,v in data.items()},sort_keys=True).encode()}
    with zipfile.ZipFile(path,"x") as z:
        for name,value in sorted(payload.items()):
            z.writestr(zipfile.ZipInfo(name,(2026,12,23,0,0,0)),value,compress_type=zipfile.ZIP_DEFLATED)
    if unpack(path)!=data:
        raise ValueError("zipapp mismatch")
    print("Validated",path,sha(path.read_bytes()))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    build(ap.parse_args().output)
