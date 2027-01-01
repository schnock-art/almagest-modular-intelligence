"""Nodian XXV. Public deterministic examples only."""
import json
import random
import sys
from i5_plan import episode
from i5_probes import unpack, retain, recover
from m314_store import ROOT, digest


def example():
    gallery = ROOT/"docs/i34-gallery"
    for key in ("botanical","tapestry","reef"):
        asset = json.loads((gallery/"garden-1-record.json").read_bytes())[key]
        if digest((gallery/asset["file"]).read_bytes())!=asset["sha"]:
            raise ValueError("garden drift")
    raw = random.Random(250030).randbytes(1000)
    pupils = []
    for bank in [0,1]:
        history = [bank]*64
        fields = unpack(retain(raw,"anticipate",[history.count(i) for i in range(4)],history,0))
        pupils.append(recover(fields,[(0,1,"sum"),(32,33,"sum"),(128,129,"product")]))
    seasons = {}
    for name,actual,predicted in [
        ("Stable","11111111","11111111"),
        ("Seasonal","11122222","11122222"),
        ("Unexpected change","11222222","11111111"),
        ("Misleading forecast","11111111","12222222"),
        ("Unanticipated objective","11111111","11111111")]:
        rows = []
        for title,policy,fee,cue,keep in [
            ("Build now","greedy",0,predicted,False),
            ("Acquire for today","break",0,predicted,False),
            ("Prepare for seasons","eight",0,predicted,False),
            ("Inspect the calendar","eight",2,actual,False),
            ("Keep a field book","eight",2,predicted,True)]:
            def play(jobs):
                result = episode(policy,list(map(int,jobs)),[False]*8,
                                 [(float(x=="1"),0) for x in cue],28-fee)
                return [result["trace"],result["states"]]
            rows.append(dict(title=title,fee=fee,cue=cue,expected=play(cue),actual=play(actual),keep=keep))
        seasons[name] = dict(jobs=actual,rows=rows)
    return {"seasons":seasons,"pupils":pupils}


if __name__=="__main__":
    out = ROOT/"docs/i5-gallery/season.js"
    source = "const garden = "+json.dumps(example(),separators=(",",":"))+";\n"
    if "--write" in sys.argv:
        out.parent.mkdir(exist_ok=True)
        out.write_text(source,encoding="utf8")
    elif out.read_text(encoding="utf8")!=source:
        raise ValueError("exhibition drift")
    print("Verified 25 choices, two field books and three registered I3/I4 garden assets")
