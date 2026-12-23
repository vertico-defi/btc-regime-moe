"""Install the worker-only repair over the original forward workspace.

Executable zipapp entry point. No archived third-party code or data is executed.
"""
from pathlib import Path
import fcntl
import json
import hashlib
import os
import shutil
import sys
import tempfile
import zipfile

ORIGINAL="3659e0f6263736422373a19182d936e87004fc4621c2d30f9358fbf292b47108"
FILES=("monitor.py","test_shutdown.py","test_live_check.py","verify_pilot.py","verify_live.py","resume_forward.py","install_resume.py","test_resume.py")

def need(condition,message):
    if not condition:
        raise RuntimeError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def unpack(source):
    with zipfile.ZipFile(source) as z:
        names=z.namelist()
        need(len(set(names))==len(names) and set(names)==set(FILES)|{"__main__.py","files.json"},"unexpected update files")
        need(z.testzip() is None,"corrupt zipapp")
        data={name:z.read(name) for name in FILES}
        expected=json.loads(z.read("files.json"))
        need({k:sha(v) for k,v in data.items()}==expected,"package hash mismatch")
        return data

def interpreter(root):
    cfg=root/".python-path"
    if cfg.is_file():
        value=cfg.read_text().strip()
        need(value and Path(value).is_absolute(),"the installed .python-path must give an absolute path")
        return value
    local=root/".venv/bin/python"
    return str(local) if local.is_file() else shutil.which("python3")

def install(root,data):
    if not (root/"Gate_MoE_Forward_Codex.md").is_file() or not (root/"moe").is_file():
        raise RuntimeError("original verified installation required at "+str(root))
    need(not root.is_symlink(),"unexpected installation symlink")
    for name in FILES:
        path=root/name
        need(not path.is_symlink(),"unexpected symlink for "+name)
        if path.exists():
            allowed={sha(data[name])}
            if name=="monitor.py":
                allowed.add(ORIGINAL)
            need(sha(path.read_bytes()) in allowed,"locally edited "+name+" requires a reviewed merge, nothing overwritten")
    monitor=root/"monitor.py"
    need(monitor.exists(),"original monitor missing")
    current={name for name in FILES if (root/name).is_file() and (root/name).read_bytes()==data[name]}
    if current==set(FILES):
        return
    need(not (root/"paper_state"/"paper.sqlite3").exists(),"preserving existing production history, no in-place change")
    private=root/"private"
    private.mkdir(exist_ok=True,mode=0o700)
    need(not private.is_symlink(),"private folder symlink")
    # Refuse to touch an active pilot, including one whose last panel incorrectly says STOPPED.
    for path in root.glob("**/writer.lock"):
        if any(s in (".venv",".git") for s in path.parts):
            continue
        need(not path.is_symlink(),"unexpected lock symlink")
        with path.open('rb') as f:
            try:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("a local writer still holds "+str(path)+"; inspect its actual process before updating") from exc
    original=monitor.read_bytes()
    if sha(original)==ORIGINAL:
        old=private/"monitor.original.py.bak"
        if not old.exists():
            with old.open("xb") as f:
                f.write(original)
        need(sha(old.read_bytes())==ORIGINAL,"cannot verify preserved original")
    with tempfile.TemporaryDirectory(dir=private) as td:
        folder=Path(td)
        for name,value in data.items():
            compile(value,name,"exec")
            (folder/name).write_bytes(value)
        for name in (*FILES[1:],FILES[0]):
            if name not in current:
                os.replace(folder/name,root/name)
    (private/"resume-source.json").write_text(json.dumps({k:sha(v) for k,v in data.items()},indent=2))

def main():
    os.umask(0o077)
    root=Path.home()/"TradingUni/experiments/gate_moe_forward"
    need(root.is_dir(),"the local forward workspace is missing")
    data=unpack(Path(sys.argv[0]).resolve())
    python=interpreter(root)
    need(python and os.access(python,os.X_OK),"missing installed Python interpreter")
    need(os.access(root/"moe",os.X_OK),"installed moe wrapper is not executable")
    with (root/".install-resume.lock").open("a+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        install(root,data)
    os.chdir(root)
    print("Forward code ready. Checking local prerequisites.",flush=True)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
             OMP_NUM_THREADS="1",CUDA_VISIBLE_DEVICES="")
    os.execve(python,[python,"-Bu",str(root/"resume_forward.py")],env)

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"INCOMPLETE / {exc}")
