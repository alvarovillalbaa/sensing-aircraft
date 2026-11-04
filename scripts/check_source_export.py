"""Second installed interpreter, gitless source, blocked sockets, exact replay."""
import argparse
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from study import ROOT, write, sha


def check(interpreter):
    receipt = {"commands": [], "source_python": sys.version, "target_interpreter": str(interpreter),
               "fresh_installation": False, "network": "socket operations blocked", "gitless": True}
    def run(root, args):
        wrapper = "import sys,runpy,socket; from pathlib import Path; root=Path.cwd(); sys.path[:0]=[str(root/'src'),str(root/'scripts')];\nclass DisabledSocket(socket.socket):\n def __new__(cls,*a,**k): raise RuntimeError('network disabled')\ndef denied(*a,**k): raise RuntimeError('network disabled')\nsocket.socket=DisabledSocket;socket.create_connection=denied;socket.getaddrinfo=denied;\nsys.argv=" + repr(args) + ";runpy.run_path(sys.argv[0],run_name='__main__')"
        result = subprocess.run([str(interpreter), "-I", "-S", "-B", "-c", wrapper], cwd=root, capture_output=True, text=True, timeout=60)
        receipt["commands"].append({"args": args, "exit_code": result.returncode, "output_tail": (result.stdout + result.stderr)[-1500:]})
        if result.returncode: raise ValueError(receipt["commands"][-1])
        return result.stdout
    with tempfile.TemporaryDirectory(prefix="ae01-source-", dir="/private/tmp") as temp:
        root = Path(temp) / "source"; root.mkdir()
        data = subprocess.check_output(["git", "archive", "HEAD"], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(data)) as t: t.extractall(root, filter="data")
        assert not (root / ".git").exists()
        testscript = root / "scripts/export_tests.py"
        testscript.write_text("import unittest,socket,sys\ntry:socket.socket()\nexcept RuntimeError:pass\nelse:raise AssertionError('network available')\nresult=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests/unit'))\nsys.exit(not result.wasSuccessful())\n")
        run(root, ["scripts/export_tests.py"])
        # Python 3.12 changed float sum accumulation. Preserve discrete results
        # exactly and bound numerical roundoff, without rewriting frozen outcomes.
        replay_source = """import json,math,sys
from pathlib import Path
from study import run
stage=sys.argv[1]
if stage=='pilot': expected=json.loads(Path('results/pilot/study.json').read_text())
else:
 from study import load_study
 expected=load_study(stage)
actual=run(stage)
differences=[]
def compare(a,b,path=''):
 if isinstance(a,float) and isinstance(b,float):
  error=abs(a-b)/max(1,abs(a),abs(b))
  if error>2e-12: raise AssertionError((path,a,b,error))
  if a!=b:differences.append(error)
 elif isinstance(a,dict):
  assert a.keys()==b.keys(),path
  for k in a:compare(a[k],b[k],path+'/'+k)
 elif isinstance(a,list):
  assert len(a)==len(b),path
  for i,(x,y) in enumerate(zip(a,b)):compare(x,y,path+'/'+str(i))
 else: assert type(a)==type(b) and a==b,(path,a,b)
compare(expected,actual)
print(json.dumps({'stage':stage,'discrete_values':'exact','numerical_gate':2e-12,'differing_float_values':len(differences),'maximum_normalized_difference':max(differences,default=0)}))
"""
        (root / "scripts/export_replay.py").write_text(replay_source)
        main_replay = json.loads(run(root, ["scripts/export_replay.py", "main"]))
        run(root, ["scripts/verify.py"])
        run(root, ["scripts/analyze.py", "main", "--check"])
        run(root, ["scripts/analyze.py", "pilot", "--check"])
        run(root, ["scripts/diagnostics.py", "--check"])
        run(root, ["scripts/export.py", "--check"])
        cli = root / "scripts/export_cli.py"
        cli.write_text("import json,sys\nfrom sensing_aircraft.cli import main\nsys.argv=['sensing-aircraft','evaluate','examples/evaluate.json']\nsys.exit(main())\n")
        output = json.loads(run(root, ["scripts/export_cli.py"]))
        def close(a, b):
            if isinstance(a, float) and isinstance(b, float):
                assert abs(a - b) / max(1, abs(a), abs(b)) <= 2e-12
            elif isinstance(a, dict):
                assert a.keys() == b.keys()
                for k in a: close(a[k], b[k])
            elif isinstance(a, list):
                assert len(a) == len(b)
                for x, y in zip(a, b): close(x, y)
            else: assert type(a) == type(b) and a == b
        close(output, json.loads((root / "examples/trajectory.json").read_text()))
        pilot = Path(temp) / "pilot"; pilot.mkdir()
        with tarfile.open(root / "results/pilot/source.tar.gz", "r:gz") as t: t.extractall(pilot, filter="data")
        (pilot / "scripts/export_replay.py").write_text(replay_source)
        pilot_replay = json.loads(run(pilot, ["scripts/export_replay.py", "pilot"]))
        receipt["target_python"] = subprocess.check_output([str(interpreter), "--version"], text=True).strip()
        receipt["source_revision"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        receipt["CLI_payload_match"] = "All non-float values exact; floats within 2e-12 normalized error"
        receipt["tables_figures_envelopes"] = "byte-identical"
        receipt["original_pilot_source_replayed"] = True
        receipt["simulation_replay"] = {"main": main_replay, "pilot": pilot_replay,
                                        "limit": "Cross-interpreter floating roundoff bounded; all non-float outputs exact. Original frozen outcomes unchanged."}
    receipt["temporary_resources_removed"] = True
    write("docs/results/2026/11-04/source-export.json", receipt)
    print(json.dumps({k: v for k, v in receipt.items() if k != "commands"}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--python", type=Path, required=True)
    check(p.parse_args().python)
