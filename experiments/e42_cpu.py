"""Development-only CPU feasibility checks."""
from e42_verify import image,PROMPT
from e42_local import STUDY,server,Meter,G,payload,summary,atomic,encode


def run(legacy=False):
    m=Meter()
    rows=[]
    tag="cpu-pilot" if legacy else "cpu-clean"
    with server("cpu",STUDY/(tag+".log"),legacy) as owner:
        for t in [6,12]:
            for i in range(2):
                body=payload(G,"cpu","Answer just the number. How many red cubes: blue sphere, red cube, red cube?",8,threads=t)
                if i:
                    body=payload(G,"cpu",PROMPT,32,image(12.1+t,34.1),threads=t)
                r=m.infer(owner,body)
                print(t,summary(r),flush=True)
                rows.append(r)
                atomic(STUDY/(tag+".json"),encode(rows))
                if r["vram"]!=0 or r["error"]:
                    raise RuntimeError("CPU placement or inference")
    m.close()


if __name__=="__main__":
    run()
