"""Pinned local evaluation only. No external content in Git."""
from pathlib import Path
from time import perf_counter_ns as now
from urllib.request import Request, urlopen
from m314_store import ROOT, atomic, digest

CACHE=ROOT/"target/b1"
GH="https://raw.githubusercontent.com/"
C="https://dl.fbaipublicfiles.com/clevr/CLEVR_v1.0_no_images.zip"
D="https://codait-cos-dax.s3.us.cloud-object-storage.appdomain.cloud/dax-doclaynet/1.0.0/DocLayNet_core.zip"
G="3101c7d5072418e28b9008a6636bde82a006892c"
S="c4b756cbc010d75c912f16c42c8f15dc6b7e6c8f"
FILES={
"clevr":(C,0,89363837,"d4435dceab30022b64f7d34b3ec217162bfc1c2950c79999784750ced22674c4"),
"doclaynet-val":(D,87609366,8441777,"951884bbbab51dbe83f48a6541ed4d067b4b3d6d7043f05bb3b89f844e8461d5"),
"doclaynet-test":(D,493,5792543,"3df90cd2db08bca61f2e0d57813c1a3f61bc50148f695e79c3f17a82a0c0aaf0")}
for name,base,train,test,hashes in [
    ("gsm8k",GH+"openai/grade-school-math/"+G+"/","grade_school_math/data/{}.jsonl",
     [1062,4166206,749738],["86bbb73e855821d7c401912fd4bf82e34313e6e3b6fd6f909f2b6cc9e209a53b",
     "17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465",
     "3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14"]),
    ("scan",GH+"brendenlake/SCAN/"+S+"/","add_prim_split/tasks_{}_addprim_jump.txt",
     [1532,2579619,1531555],["5caff9408d400e1d9b271bf48b967154cdf6a37c16c965f91775da3af9291f67",
     "e3c78485692e028eed4205e1b8b3fd0e785ef2c12d45b5b89204dadf5b239e23",
     "8147ae2651422c701162e174d9d66158daa57858a26b30317ac61797118ac7a5"])]:
    for split,size,h in zip(["license","train","test"],test,hashes,strict=True):
        FILES[name+"-"+split]=(base+("LICENSE" if split=="license" else train.format(split)),0,size,h)

INFO={
"clevr":("1.0","Facebook 2017 CC BY 4.0","https://cs.stanford.edu/people/jcjohns/clevr/",
         "structured scene + program -> categorical answer","image","train val test","val","val",
         "supplied functional execution, no pixels or text parser","answer equality","30 s CPU, 2 GB RAM"),
"gsm8k":(G,"OpenAI 2021 MIT","https://huggingface.co/datasets/openai/gsm8k",
         "question text -> exact final number","normalised story","train test","train","test",
         "requires text reasoning, evaluator-only worked expressions","final number equality","2 s CPU, 64 MB RAM"),
"scan":(S,"Lake and Baroni, Facebook BSD notice","https://github.com/brendenlake/SCAN",
        "command text -> action sequence","command","addprim_jump train test","train","test",
        "requires compositional command interpretation","sequence equality","2 s CPU, 64 MB RAM"),
"doclaynet":("1.0.0","IBM DocLayNet CDLA-Permissive-1.0","https://huggingface.co/datasets/docling-project/DocLayNet",
         "COCO page + boxes -> pixel rectangles","doc_name","train val test","val","test",
         "annotation check only, no detection or inferred hierarchy","rectangle compatibility, no mAP","5 s CPU, 512 MB RAM")}
DEFERRED="ARC-AGI-2 ChartQA TextVQA TextOCR GQA COCO-Text DocVQA ICDAR AI2D DROP SVHN FUNSD UFPR-ADMR MNIST Moving-MNIST ProofWriter CLUTRR MATH FinQA SuiteSparse SNAP KITTI nuScenes TUM-RGB-D EuRoC DAVIS HumanEval SWE-bench Terminal-Bench-2".split()


def registry(name):
    if name in DEFERRED:
        return dict(id=name,status="hold",screen="docs/benchmarks.md",acquisition=False)
    meta=dict(zip("revision attribution source schema group official development evaluation limitations metric estimate".split(),
                  INFO[name],strict=True))
    files={k:v for k,v in FILES.items() if k.startswith(name)}
    return dict(id=name,registry=1,reviewed="2026-12-27",use="local evaluation only, retain notices",
                files=files,cache_bytes=sum(x[2] for x in files.values()),**meta)


def prepare(name,online=False):
    ms=0
    start=now()
    for k,(url,offset,size,h) in registry(name)["files"].items():
        path=CACHE/k
        if not path.exists():
            if not online:
                raise ValueError("offline cache miss; use prepare --download")
            t=now()
            end=offset+size-1
            headers={"Range":f"bytes={offset}-{end}"} if offset else {}
            with urlopen(Request(url,headers=headers),timeout=90) as response:
                if offset and (response.status!=206 or response.headers.get("Content-Range")!=
                               f"bytes {offset}-{end}/30012083650"):
                    raise ValueError("range required")
                data=response.read(size+1)
            ms+=(now()-t)/1e6
            if len(data)!=size or digest(data)!=h:
                raise ValueError("unexpected upstream revision")
            atomic(path,data)
        if path.stat().st_size!=size or digest(path.read_bytes())!=h:
            raise ValueError("corrupt cache "+k)
    return dict(download_ms=ms,prepare_ms=(now()-start)/1e6-ms)
