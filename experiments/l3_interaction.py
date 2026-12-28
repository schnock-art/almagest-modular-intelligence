"""Read-only consequence probes. No destination, actuator or persistent permission."""
from language import require
from m314_store import encode,digest


def alternatives(objects,axis):
    require(axis in ("image","local"),"frame")
    choices={}
    for ref in objects:
        if ref["shape"]!="sphere":
            continue
        sign=1 if axis=="image" else ref.get("heading")
        require(sign in (-1,1),"missing_orientation")
        selected=[x for x in objects if x["color"]=="red" and (x["x"]-ref["x"])*sign<0]
        choices[ref["id"]]=[x["id"] for x in sorted(selected,key=lambda x:x["x"])]
    require(choices,"missing_reference")
    return choices


def request(scene,axis,goal):
    require(goal in ("count","ids","list","target"),"unknown_goal")
    require(scene.get("complete") is True,"unknown_collection")
    require(len(set(o["id"] for o in scene["objects"]))==len(scene["objects"]),"duplicate")
    opts=alternatives(scene["objects"],axis)
    values={k:len(v) if goal=="count" else v[0] if goal=="target" and v else tuple(v)
            for k,v in opts.items()}
    ask=len(set(values.values()))>1
    return dict(status="clarify" if ask else "agreement",values=values,revision=scene["revision"],
                goal=goal,question="Which sphere ID?" if ask else None,
                binding=digest(encode([scene,axis,goal])),unresolved=len(opts)>1,effects=[])


def reply(scene,axis,state,answer):
    current=request(scene,axis,state["goal"])
    require(state==current and current["status"]=="clarify","changed_binding")
    require(type(answer)==dict and set(answer)=={"binding","id"} and answer["binding"]==current["binding"],"context")
    require(type(answer["id"])==str and answer["id"] in current["values"],"clarify_again")
    return dict(value=current["values"][answer["id"]],reference=answer["id"],
                binding=current["binding"],revision=current["revision"],effects=[])


def example():
    objs=[dict(id=str(x),x=x,color="red",shape="cube") for x in (1,2,7,8)]
    objs.extend([dict(id="L",x=3,heading=1,color="blue",shape="sphere"),
                 dict(id="R",x=6,heading=-1,color="blue",shape="sphere")])
    return dict(complete=True,revision=1,objects=objs,relationships={})
