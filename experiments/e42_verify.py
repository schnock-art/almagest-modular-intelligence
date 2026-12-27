"""Unscored startup and display checks."""
import base64
from e42_local import STUDY,server,Meter,G,Q,X,inventory,payload,summary,atomic,encode
from sources import panel,cv
from e4_local import PROMPT


def image(a,b):
    return base64.b64encode(cv.imencode(".png",panel(a,b))[1]).decode()


def verify():
    meter=Meter()
    print("nvml",meter.gpu.sample(),flush=True)
    with server("gpu",STUDY/"verify.log") as proc:
        info=inventory()
        atomic(STUDY/"inventory.json",encode(info))
        rows=[]
        for m in [G,X,Q]:
            for i in range(2):
                body=payload(m,"gpu",PROMPT if m!=Q else "Return only 5+7 as a number.",48,
                             image(11.1+i,24.2) if m!=Q else None)
                r=meter.infer(proc,body)
                print(m,summary(r),flush=True)
                rows.append(r)
                atomic(STUDY/"verify.json",encode(rows))
    meter.close()


if __name__=="__main__":
    verify()
