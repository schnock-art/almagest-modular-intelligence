"""Synthetic development prompts only."""
import base64
import json
from e42_local import STUDY,G,X,Q,payload,server,Meter,summary,atomic,encode,inventory
from e42_bridge import TYPED,OPS,schema
from sources import panel,cv

S="qwen2.5-coder:0.5b"
OCR="Transcribe two display rows exactly. Format A <number> C then B <number> C on separate lines. Preserve units and precision. If unreadable return refuse. No other text."
JOINT=OCR+""" Add a third line with only true, false, unknown or refuse. Require A above B, both Celsius. Test A > 0 and B > 25 and B-A >= 10. Allow half a last digit of uncertainty per reading. If uncertain return unknown. Invalid labels or units require refuse."""


def pilot():
    m=Meter()
    path=STUDY/"development.json"
    if path.exists():
        raise ValueError("development record exists")
    rows=[]
    for mode,models in [("gpu",[G,X,Q,S]),("cpu",[S])]:
        with server(mode,STUDY/("development-"+mode+".log")) as owner:
            meta=inventory()
            atomic(STUDY/"models.json",encode(meta))
            for model in models:
                for i in range(4):
                    pic=None
                    fmt=None
                    ctx,batch=(2048,128) if i==3 else (4096,512)
                    if model in (G,X):
                        rgb=panel(-2.1,33.5)
                        if i==3:
                            rgb=cv.resize(rgb,(400,200))
                        pic=base64.b64encode(cv.imencode(".png",rgb)[1]).decode()
                        prompt=JOINT if i==2 and model==G else OCR
                    else:
                        prompt=TYPED+"\nHow many cylinders are left of the yellow ball?"
                        if i!=2:
                            fmt=schema(["op","a","b"],OPS)
                    b=payload(model,mode,prompt,48,pic,fmt,12,ctx,batch)
                    r=m.infer(owner,b)
                    print(mode,model,i,summary(r),flush=True)
                    rows.append([mode,model,i,r])
                    atomic(path,encode(rows))
    m.close()


if __name__=="__main__":
    pilot()
