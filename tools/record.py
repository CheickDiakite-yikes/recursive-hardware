"""Serial commands. A fresh directory per attempt. Preserve partial logs on failure."""
import hashlib, json, os, platform, signal, subprocess, time
from pathlib import Path

def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def save(path,obj):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    temp.replace(path)

class Run:
    def __init__(self,d):
        self.d=Path(d)
        self.d.mkdir(parents=True,exist_ok=False)

    def call(self,name,*cmd,timeout=90):
        cmd=list(map(str,cmd))
        base=self.d/name
        out=Path(str(base)+'.out')
        with out.open('xb') as o,Path(str(base)+'.err').open('xb') as e:
            start=time.monotonic()
            event=dict(command=cmd,stage=name,timeout_s=timeout,utc=time.strftime('%FT%TZ',time.gmtime()))
            p=subprocess.Popen(cmd,stdout=o,stderr=e,start_new_session=True)
            while True:
                pid,status,usage=os.wait4(p.pid,os.WNOHANG)
                if pid: break
                if time.monotonic()-start>timeout:
                    os.killpg(p.pid,signal.SIGKILL)
                    _,status,usage=os.wait4(p.pid,0)
                    event['timeout']=True
                    break
                time.sleep(.002)
            p.returncode=os.waitstatus_to_exitcode(status)
            event.update(exit=p.returncode,wall_s=time.monotonic()-start,
                         peak_rss_bytes=usage.ru_maxrss*(1 if platform.system()=='Darwin' else 1024))
        event['stdout_sha']=sha(out)
        with (self.d/'events.jsonl').open('a') as f: print(json.dumps(event),file=f)
        if p.returncode or event.get('timeout'):
            print(Path(str(base)+'.err').read_text()[-1200:])
            raise RuntimeError(event)
        return out.read_text()

def require(ok,reason):
    if not ok: raise ValueError(reason)
