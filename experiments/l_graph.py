"""Post-L1 diagnostic. Typed backward references with no dynamic calls."""
from language import LEX,REL,require
from b1 import execute


def graph(program,s,expected):
    require(type(program)==list and 1<=len(program)<=48,"budget")
    types=[]
    used=set()
    for i,row in enumerate(program):
        require(isinstance(row,(tuple,list)) and len(row)==3,"node")
        op,refs,params=row
        require(type(op)==str and type(refs)==list and type(params)==list,"structure")
        require(all(type(j)==int and 0<=j<i for j in refs),"edge")
        used.update(refs)
        arg=[types[j] for j in refs]
        spec={"scene":([], "set"),"unique":(["set"],"object"),"count":(["set"],"integer"),
              "exist":(["set"],"truth"),"relate":(["object"],"set"),
              "union":(["set","set"],"set"),"intersect":(["set","set"],"set"),
              "less_than":(["integer","integer"],"truth"),"greater_than":(["integer","integer"],"truth")}
        for field in LEX:
            spec["filter_"+field]=(["set"],"set")
            spec["query_"+field]=(["object"],field)
            spec["same_"+field]=(["object"],"set")
        for field in [*LEX,"integer"]:
            spec["equal_"+field]=([field,field],"truth")
        require(op in spec and spec[op][0]==arg,"type")
        domain=REL if op=="relate" else LEX[op[7:]] if op.startswith("filter_") else None
        if domain:
            require(len(params)==1 and type(params[0])==str and params[0] in domain,"predicate")
        else:
            require(not params,"unexpected_parameter")
        types.append(spec[op][1])
    require(used==set(range(len(program)-1)) and types[-1]==expected,"scope")
    y=execute(s["objects"],s["relationships"],program)
    require(y is not None,"unresolved")
    return y
