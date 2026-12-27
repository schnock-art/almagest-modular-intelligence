"""Private loopback-only Ollama sessions and gross E1 + NVML samples."""
from contextlib import contextmanager
import ctypes as ct
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import subprocess
from threading import Event,Thread
from time import perf_counter_ns as now,sleep

from e4 import Package,psutil
from m314_store import BASE,ROOT,encode,digest,atomic

EXE=Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe"
PORT=18247
G="gemma3:4b"
Q="qwen2.5-coder:latest"
X="longwayxu/xiaomi-ocr-0:bf16"
STUDY=BASE/"e42"


class GPU:
    def __init__(self):
        self.lib=ct.WinDLL("nvml.dll")
        self.handle=ct.c_void_p()
        if self.lib.nvmlInit_v2() or self.lib.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(self.handle)):
            raise RuntimeError("NVML")
    def get(self,field,t,*args):
        v=t()
        if getattr(self.lib,"nvmlDeviceGet"+field)(self.handle,*args,ct.byref(v)):
            return None
        return v.value if hasattr(v,"value") else list(v)
    def sample(self):
        mem=self.get("MemoryInfo",ct.c_ulonglong*3)
        util=self.get("UtilizationRates",ct.c_uint*2)
        return [now(),self.get("PowerUsage",ct.c_uint),self.get("TotalEnergyConsumption",ct.c_ulonglong),
                mem[1] if mem else None,util[0] if util else None,self.get("Temperature",ct.c_uint,0),
                self.get("CurrentClocksThrottleReasons",ct.c_ulonglong)]
    def close(self):
        self.lib.nvmlShutdown()


def request(route,body=None,timeout=150):
    c=HTTPConnection("127.0.0.1",PORT,timeout=timeout)
    try:
        c.request("POST" if body else "GET","/api/"+route,encode(body) if body else None,{"Content-Type":"application/json"})
        reply=c.getresponse()
        if reply.status!=200:
            raise ValueError(reply.read()[:180])
        if not body or not body.get("stream"):
            return json.loads(reply.read())
        first=None
        chunks=[]
        for line in reply:
            r=json.loads(line)
            if r.get("error"):
                raise ValueError(str(r["error"])[:120])
            if r.get("response"):
                first=first or now()
                chunks.append(r["response"])
            if r.get("done"):
                r["response"]="".join(chunks)
                r["first"]=first
                return r
        raise ValueError("truncated stream")
    finally:
        c.close()


@contextmanager
def server(mode,path,legacy=False):
    path.parent.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{PORT}",OLLAMA_NO_CLOUD="1",OLLAMA_NUM_PARALLEL="1",
             OLLAMA_MAX_LOADED_MODELS="1",OLLAMA_KEEP_ALIVE="10m")
    if not legacy:
        env.pop("OMP_THREAD_LIMIT",None)
    if mode=="cpu":
        env.update(CUDA_VISIBLE_DEVICES="-1",ROCR_VISIBLE_DEVICES="-1")
    try:
        request("version",timeout=1)
    except OSError:
        pass
    else:
        raise RuntimeError("private port in use")
    with path.open("ab") as log:
        proc=subprocess.Popen([EXE,"serve"],env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("private server failed")
                try:
                    request("version",timeout=1)
                    break
                except OSError:
                    sleep(.1)
            else:
                raise RuntimeError("startup timeout")
            yield psutil.Process(proc.pid)
        finally:
            if proc.poll() is None:
                children=psutil.Process(proc.pid).children(recursive=True)
                proc.terminate()
                proc.wait(timeout=10)
                for child in children:
                    try:
                        if child.is_running():
                            child.terminate()
                    except psutil.NoSuchProcess:
                        pass


def inventory():
    models={}
    for m in request("tags")["models"]:
        s=request("show",dict(model=m["name"]))
        info=s["model_info"]
        models[m["name"]]=dict(digest=m["digest"],bytes=m["size"],details=m["details"],capabilities=s["capabilities"],
          parameters=info.get("general.parameter_count"),context=info.get(s["details"]["family"]+".context_length"),
          licence=(str(s.get("license") or "").strip().splitlines() or [None])[0])
    return dict(version=request("version"),models=models)


def payload(model,mode,prompt,limit,image=None,fmt=None,threads=8,ctx=4096,batch=512):
    body=dict(model=model,prompt=prompt,stream=True,keep_alive="10m",
        options=dict(seed=112000,temperature=0,num_thread=threads,num_predict=limit,
                     num_ctx=ctx,num_batch=batch,num_gpu=0 if mode=="cpu" else 99))
    if model==X:
        body["think"]=False
    if image:
        body["images"]=[image]
    if fmt:
        body["format"]=fmt
    return body


class Meter:
    def __init__(self):
        self.gpu=GPU()
        self.pkg=Package()
    def close(self):
        self.pkg.close()
        self.gpu.close()
    def observe(self,owner,fn):
        def usage():
            procs=[psutil.Process()]
            if owner:
                procs.extend([owner,*owner.children(recursive=True)])
            cpu=ram=peak=0
            for p in procs:
                try:
                    cpu+=sum(p.cpu_times()[:2])
                    mem=p.memory_info()
                    ram+=mem.rss
                    peak+=mem.peak_wset
                except psutil.NoSuchProcess:
                    pass
            return cpu,ram,peak
        cpu,ram,_=usage()
        samples=[]
        stop=Event()
        def sample():
            while not stop.wait(.05):
                samples.append(self.gpu.sample())
        thread=Thread(target=sample,daemon=True)
        thread.start()
        samples.append(self.gpu.sample())
        lo=self.pkg.read()
        start=now()
        try:
            result=fn()
        except (TimeoutError,OSError,ValueError,KeyError) as exc:
            result={"error":str(exc)[:200]}
        finally:
            end=now()
            hi=self.pkg.read()
            stop.set()
            thread.join()
            samples.append(self.gpu.sample())
        finish,after,peak=usage()
        meta=dict(ns=end-start,cpu=finish-cpu,ram=after,peak=peak,ram_change=after-ram,
                  pkg=(hi-lo)*3.6e-9 if hi>lo else None,samples=samples,start=start)
        return meta,result
    def infer(self,owner,body,timeout=150):
        meta,r=self.observe(owner,lambda:request("generate",body,timeout))
        loaded=request("ps")["models"]
        current=next((m for m in loaded if m["name"]==body["model"]),{})
        out={k:r.get(k) for k in ("response","error","done_reason","load_duration","prompt_eval_count",
                "prompt_eval_duration","eval_count","eval_duration","total_duration")}
        out.update(ttft=r["first"]-meta["start"] if r.get("first") else None,
                   vram=current.get("size_vram"),resident=current.get("size"),model=current.get("digest"),
                   bytes=len(encode(body)),**meta)
        return out


def summary(r):
    s=r["samples"]
    return (round(r["ns"]/1e9,3),r["vram"],max(x[4] for x in s),r["prompt_eval_count"],r["eval_count"],
            (r["response"] or r["error"] or "")[:90])

