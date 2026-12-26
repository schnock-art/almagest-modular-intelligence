"""Optional offline comparison. Windows, preinstalled local model only."""
import base64
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import random
import subprocess
import time

from e4 import Engine, Package, BASE, atomic, encode, exclusive, observe, psutil
from sources import cv, panel, frame

MODEL="gemma3:4b"
PORT=18243
PROMPT=("Transcribe both rows of this Celsius display. Return only two lines exactly as shown, "
        "formatted A <number> C and B <number> C with one decimal digit. No explanation.")


def request(route,body=None):
    conn=HTTPConnection("127.0.0.1",PORT,timeout=min(100,max(.1,deadline-time.monotonic())))
    try:
        conn.request("POST" if body else "GET","/api/"+route,encode(body) if body else None,
                     {"Content-Type":"application/json"})
        response=conn.getresponse()
        obj=json.loads(response.read())
        if response.status!=200:
            raise ValueError(obj.get("error"))
        return obj
    finally:
        conn.close()


def trial(engine,pair,model):
    a,b=pair
    rgb=panel(a/10,b/10)
    if model:
        payload=base64.b64encode(cv.imencode(".png",cv.cvtColor(rgb,cv.COLOR_RGB2BGR))[1]).decode()
        row=request("generate",dict(model=MODEL,images=[payload],prompt=PROMPT,stream=False,
                    options=dict(num_gpu=0,num_thread=6,temperature=0,num_predict=64,num_ctx=2048,seed=76004)))
        text=row["response"]
    else:
        tokens,_=engine.extract(frame(rgb),timed=False)
        text=" ".join(t["text"] for t in tokens)
    return dict(ok="".join(text.split())==f"A{a/10:.1f}CB{b/10:.1f}C",text=text[:256])


def run(server):
    start=time.monotonic()
    global deadline
    deadline=start+300
    for _ in range(100):
        if server.poll() is not None:
            raise RuntimeError("local server failed")
        try:
            tags=request("tags")
            break
        except ConnectionError:
            time.sleep(.1)
    else:
        raise TimeoutError("startup")
    if not any(m["name"]==MODEL for m in tags["models"]):
        raise ValueError("model unavailable")
    rng=random.Random(76004)
    meter=Package()
    results=[]
    try:
        with Engine() as engine:
            for use in (False,True):
                trial(engine,(123,321),use)
            loaded=request("ps")["models"][0]
            if loaded["size_vram"]!=0 or loaded["name"]!=MODEL:
                raise ValueError("unexpected placement")
            owner=psutil.Process(server.pid)
            pairs=[(170,340),(100,250),(210,320),(151,310),(190,180),(100,251)]
            rng.shuffle(pairs)
            for pair in pairs:
                for use in rng.sample([False,True],2):
                    if time.monotonic()-start>=300:
                        raise TimeoutError("study budget")
                    processes=[psutil.Process()]
                    if use:
                        processes.extend([owner,*owner.children(recursive=True)])
                    row,data=observe(lambda:trial(engine,pair,use),processes,meter)
                    results.append(dict(pair=pair,model=use,**row,**data))
                    atomic(folder/"partial.json",encode(results))
            out=dict(version=request("version"),model=loaded["digest"],rows=results)
            atomic(folder/"result.json",encode(out))
            print(out["version"],out["model"])
            for use in (False,True):
                print(use,[(x["pair"],x["ok"],round(x["ns"]/1e6)) for x in results if x["model"]==use])
    finally:
        meter.close()


if __name__=="__main__":
    exe=Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe"
    env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{PORT}",OLLAMA_NO_CLOUD="1",
             CUDA_VISIBLE_DEVICES="-1",ROCR_VISIBLE_DEVICES="-1")
    folder=BASE/"e4"/f"local-{time.time_ns()}"
    folder.mkdir(parents=True)
    with exclusive(BASE/"benchmark.lock"), (folder/"local.log").open("wb") as log:
        proc=subprocess.Popen([exe,"serve"],env=env,stdout=log,stderr=log,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            run(proc)
        except TimeoutError:
            raise SystemExit(f"Time limit reached. Partial pairs if available in {folder}")
        finally:
            proc.terminate()
            proc.wait(timeout=10)
