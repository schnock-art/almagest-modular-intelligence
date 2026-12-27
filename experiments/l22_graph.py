"""Experimental, read-only semantic DAG. No evaluation labels in planning."""
from language import LEX,REL,require
from l_graph import graph

SPEC={"scene":((),"set"),"unique":(("set",),"object"),"count":(("set",),"integer"),
      "exist":(("set",),"truth"),"relate":(("object",),"set"),"not":(("truth",),"truth")}
for name in ("intersect","union","difference"):
    SPEC[name]=(("set","set"),"set")
for name in ("every","some"):
    SPEC[name]=(("set","set"),"truth")
for name in ("and","or","implies"):
    SPEC[name]=(("truth","truth"),"truth")
for name in ("less_than","greater_than","equal_integer"):
    SPEC[name]=(("integer","integer"),"truth")
for k in LEX:
    SPEC["filter_"+k]=(("set",),"set")
    SPEC["query_"+k]=(("object",),k)
    SPEC["same_"+k]=(("object",),"set")
    SPEC["equal_"+k]=((k,k),"truth")


def plan(steps,expected=None):
    require(isinstance(steps,list) and 1<=len(steps)<=48,"budget")
    nodes=[]
    index={}
    ids=[]
    used=set()
    fields=set()
    for i,row in enumerate(steps):
        require(isinstance(row,(tuple,list)) and len(row)==3,"node")
        op,refs,params=row
        require(type(op)==str and op in SPEC and type(refs)==list and type(params)==list,"operation")
        require(all(type(j)==int and 0<=j<i for j in refs),"edge")
        args=tuple(ids[j] for j in refs)
        require(tuple(SPEC[nodes[j][0]][1] for j in args)==SPEC[op][0],"type")
        domain=REL if op=="relate" else LEX[op[7:]] if op.startswith("filter_") else None
        require((len(params)==1 and type(params[0])==str and params[0] in domain) if domain else not params,"predicate")
        if op.startswith(("filter_","same_","query_")):
            fields.add(op.split("_")[1])
        used.update(refs)
        key=(op,args,tuple(params))
        if key not in index:
            index[key]=len(nodes)
            nodes.append((op,list(args),params.copy()))
        ids.append(index[key])
    require(used==set(range(len(steps)-1)),"scope")
    result=SPEC[nodes[-1][0]][1]
    require(result not in ("object","set") and expected in (None,result),"result")
    return dict(schema="ami.semantic.v2",nodes=nodes,result=result,fields=sorted(fields))


def run(steps,s,expected=None):
    dag=plan(steps,expected)
    require(s.get("complete") is True,"unknown_collection")
    require(s.get("frame")=="observer","frame")
    objs=s["objects"]
    require(len(objs)<=64,"objects")
    require(all(o.get(k) in LEX[k] for o in objs for k in dag["fields"]),"unknown_attribute")
    if "ids" in s:
        require(len(s["ids"])==len(objs)==len(set(s["ids"])),"duplicate")
    for op,_,p in dag["nodes"]:
        if op=="relate":
            links=s.get("relationships",{}).get(p[0])
            require(isinstance(links,list) and len(links)==len(objs),"missing_relation")
            for i,row in enumerate(links):
                require(type(row)==list and all(type(j)==int and 0<=j<len(objs) and j!=i for j in row)
                        and len(row)==len(set(row)),"edge")
    if not any(o in ("difference","some","every","not","and","or","implies") for o,_,_ in steps):
        return graph(dag["nodes"],s,dag["result"])
    values=[]
    for op,refs,p in dag["nodes"]:
        a=[values[j] for j in refs]
        field=op.split("_")[-1]
        if op=="scene": v=set(range(len(objs)))
        elif op.startswith("filter_"): v={j for j in a[0] if objs[j][field]==p[0]}
        elif op=="unique":
            require(len(a[0])==1,"unresolved")
            v=next(iter(a[0]))
        elif op=="relate": v=set(s["relationships"][p[0]][a[0]])
        elif op.startswith("same_"): v={j for j,x in enumerate(objs) if j!=a[0] and x[field]==objs[a[0]][field]}
        elif op.startswith("query_"): v=objs[a[0]][field]
        elif op=="union": v=a[0]|a[1]
        elif op=="intersect": v=a[0]&a[1]
        elif op=="difference": v=a[0]-a[1]
        elif op=="some": v=bool(a[0]&a[1])
        elif op=="every": v=a[0]<=a[1]
        elif op=="exist": v=bool(a[0])
        elif op=="count": v=len(a[0])
        elif op=="not": v=not a[0]
        elif op=="implies": v=not a[0] or a[1]
        elif op=="and": v=a[0] and a[1]
        elif op=="or": v=a[0] or a[1]
        elif op=="less_than": v=a[0]<a[1]
        elif op=="greater_than": v=a[0]>a[1]
        else: v=a[0]==a[1]
        values.append(v)
    return ("yes" if v else "no") if type(v)==bool else str(v)


def signature(steps):
    """Structural equivalence modulo shared dependencies and commuting predicates."""
    keys=[]
    for op,refs,p in steps:
        args=[keys[j] for j in refs]
        if op.startswith("filter_"):
            x=args[0]
            base,attrs=(x[1],x[2]) if x[0]=="where" else (x,())
            key=("where",base,tuple(sorted((*attrs,(op,p[0])))))
        else:
            if op.startswith("equal_") or op in ("union","intersect","and","or"):
                args.sort()
            key=(op,tuple(args),tuple(p))
        keys.append(key)
    return keys[-1]
