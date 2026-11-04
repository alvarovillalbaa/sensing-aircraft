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
        run(root, ["scripts/study.py", "replay", "main"])
        run(root, ["scripts/verify.py"])
        run(root, ["scripts/analyze.py", "main", "--check"])
        run(root, ["scripts/analyze.py", "pilot", "--check"])
        run(root, ["scripts/export.py", "--check"])
        cli = root / "scripts/export_cli.py"
        cli.write_text("import json,sys\nfrom sensing_aircraft.cli import main\nsys.argv=['sensing-aircraft','evaluate','examples/evaluate.json']\nsys.exit(main())\n")
        output = json.loads(run(root, ["scripts/export_cli.py"]))
        assert output == json.loads((root / "examples/trajectory.json").read_text())
        pilot = Path(temp) / "pilot"; pilot.mkdir()
        with tarfile.open(root / "results/pilot/source.tar.gz", "r:gz") as t: t.extractall(pilot, filter="data")
        run(pilot, ["scripts/study.py", "replay", "pilot"])
        receipt["target_python"] = subprocess.check_output([str(interpreter), "--version"], text=True).strip()
        receipt["source_revision"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        receipt["CLI_payload_match"] = True
        receipt["tables_figures_envelopes"] = "byte-identical"
        receipt["original_pilot_source_replayed"] = True
    receipt["temporary_resources_removed"] = True
    write("docs/results/2026/11-04/source-export.json", receipt)
    print(json.dumps({k: v for k, v in receipt.items() if k != "commands"}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--python", type=Path, required=True)
    check(p.parse_args().python)
