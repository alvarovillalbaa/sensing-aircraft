"""Replay and audit distinct-view count bounds in a confined source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_shared_offset_export import GUARD, OWNER, ROOT, digest, require

STUDY=OWNER/"successors/strip-distinct-views-v1"


def verify(freeze_pin,study_pin,runtimes):
    freeze=STUDY/"freeze.json"
    require(digest(ROOT/freeze)==freeze_pin,"pinned distinct-view freeze")
    method=json.loads((ROOT/freeze).read_bytes())
    paths={Path(p):h for p,h in method["bound_workspace_sha256"].items()}
    paths.update({STUDY/p:h for p,h in method["files_sha256"].items()})
    first=STUDY/"results/first-attempt.json"
    paths.update({freeze:freeze_pin,STUDY/"results/study.json":study_pin,first:digest(ROOT/first)})
    size=sum((ROOT/p).stat().st_size for p in paths)
    require(size<=40*1024**2,"bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae01-distinct-views-",dir="/private/tmp") as tmp:
        stage=Path(tmp)
        for p,h in paths.items():
            src,dst=ROOT/p,stage/p
            require(src.resolve()==src and src.is_relative_to(ROOT) and p.parts[0] in {"sensing-aircraft","drone-coordination"}
                    and ".git" not in p.parts and digest(src)==h,"confined checked input")
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            require(digest(dst)==h,"same staged input")
        require(not any(stage.rglob(".git")),"Gitless source stage")
        entry=str(STUDY/"run_distinct.py")

        def action(name):
            cmd=[runtimes[name],"-I","-S","-B","-c",GUARD,str(ROOT),entry,name,
                 "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got=subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=600)
            require(got.returncode==0,got.stderr)
            if name=="audit":
                out=json.loads(got.stdout)
                require(out["status"]=="PASS" and out["study_sha256"]==study_pin,"independent count and geometry audit")
                index=-1
            else:
                require(got.stdout.strip()==study_pin,"byte-identical distinct-view replay")
                out=None
                index=-3
            cmd[index]="0"*64
            denied=subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            require(denied.returncode!=0 and "pinned" in denied.stderr,"incorrect experiment pin refused")
            return out

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,audit=pool.map(action,("replay","audit"))
    require(replay is None and audit is not None and not stage.exists()
            and all(digest(ROOT/p)==h for p,h in paths.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":audit,"wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "source_files":len(paths),"logical_bytes":size,"payload_bytes_copied":0,"gitless":True,
            "temporary_export_removed":True,"denial_probes_per_process":6,
            "files_sha256":{str(p):h for p,h in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args=cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
