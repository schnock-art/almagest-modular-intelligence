"""Study-only data bridge. No dynamic code, tools, files, or backend selection by model."""
from fractions import Fraction
import json
import re

from b1 import execute
from a3_external import LEX

VOCAB={v:k for k,values in LEX.items() for v in values}
REL=("left","right","front","behind")
OPS=["count","exist","color","size","shape","material","gt","lt","eq","refuse"]
ANSWER="Answer the question using the scene. Output only a single word (yes/no, attribute, refuse) or integer. Refuse ambiguous or impossible requests."
COMMON="""Translate the question to a computation on a scene of objects. Never answer it.
Words: small large; red blue green yellow gray brown cyan purple; rubber metal; cube cylinder sphere.
Use canonical words (ball=sphere, block=cube, matte=rubber, shiny=metal, big=large, tiny=small).
Filters keep matching objects. Relations left right front behind replace a single reference object with objects on that side of it. same_color same_shape same_size same_material select others sharing that attribute.
"""
TYPED=COMMON+"""Return JSON with op, a, b strings. Each argument is a space separated sequence of filters and relations starting implicitly from all objects. Empty string means all. Op count, exist, color, shape, size, material uses a only. gt lt eq compare the counts of a and b. Use op refuse for unsupported questions. Example: How many cubes left of the red ball? {"op":"count","a":"red sphere left cube","b":""}"""
PROGRAM=COMMON+"""Return JSON with key p, a space separated postfix stack program. all pushes a set. Filters and relations modify the top set. intersect union pop two sets, push one. count exist color shape size material turn a set into an answer. lt gt eq compare two answers in order. not negates yes/no. Examples: 'all blue sphere left cube count', 'all red count all metal count gt'. Use 'refuse' if unsupported."""
MATH="Translate into a single arithmetic expression using digits, decimal point, parentheses and + - * / only. Return JSON with key expr. No variables or explanations."
DIRECT_MATH="Solve the word problem. Give only the final number, without units or explanation."


def schema(fields,enums=None):
    properties={f:{"type":"string"} for f in fields}
    if enums:
        properties[fields[0]]["enum"]=enums
    return dict(type="object",properties=properties,required=list(fields),additionalProperties=False)


def decode(text,keys):
    def unique(pairs):
        d=dict(pairs)
        if len(d)!=len(pairs):
            raise ValueError("duplicate")
        return d
    if not isinstance(text,str) or len(text)>768:
        raise ValueError("length")
    try:
        v=json.loads(text,object_pairs_hook=unique)
    except (RecursionError,json.JSONDecodeError) as exc:
        raise ValueError("syntax") from exc
    if type(v)!=dict or set(v)!=set(keys) or any(type(x)!=str or len(x)>320 for x in v.values()):
        raise ValueError("fields")
    return v


def arithmetic(expr):
    # Recursive descent over a small decimal vocabulary, exact bounded rational operations.
    parts=re.findall(r"[0-9]{1,12}(?:\.[0-9]{1,6})?|[-+*/()]|\S",expr)
    if not 1<=len(parts)<=48:
        raise ValueError("tokens")
    pos=0
    def parse(level):
        nonlocal pos
        if pos>=len(parts):
            raise ValueError("operand")
        x=parts[pos]
        pos+=1
        if x=="(":
            v=parse(0)
            if pos==len(parts) or parts[pos]!=")":
                raise ValueError("parenthesis")
            pos+=1
        elif x=="-":
            v=-parse(3)
        elif re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?",x):
            v=Fraction(x)
        else:
            raise ValueError("operand")
        while pos<len(parts) and parts[pos] in ("+","-","*","/"):
            op=parts[pos]
            prec=1 if op in "+-" else 2
            if prec<=level:
                break
            pos+=1
            right=parse(prec)
            if op=="/" and not right:
                raise ValueError("division")
            v=v+right if op=="+" else v-right if op=="-" else v*right if op=="*" else v/right
            if max(v.numerator.bit_length(),v.denominator.bit_length())>128:
                raise ValueError("range")
        return v
    result=parse(0)
    if pos!=len(parts):
        raise ValueError("trailing")
    return str(result)


def compile_request(obj,style):
    if style=="typed":
        op=obj["op"]
        if op not in OPS or (op not in ("gt","lt","eq") and obj["b"].strip()):
            raise ValueError("operation")
        if op=="refuse":
            return None
        a,b=obj["a"].split(),obj["b"].split()
        if any(w not in VOCAB and w not in REL and w not in {"same_"+k for k in LEX} for w in a+b):
            raise ValueError("predicate")
        tokens=["all",*a]+(["count","all",*b,"count",op] if op in ("lt","gt","eq") else [op])
    else:
        tokens=obj["p"].split()
        if tokens==["refuse"]:
            return None
    if len(tokens)>40:
        raise ValueError("budget")
    stack=[]
    steps=[]
    def add(name,refs=(),params=()):
        steps.append((name,list(refs),list(params)))
        return len(steps)-1
    def pop(kind):
        if not stack or stack[-1][0]!=kind:
            raise ValueError("type")
        return stack.pop()[1]
    negative=False
    for i,t in enumerate(tokens):
        if t=="all":
            stack.append(("set",add("scene")))
        elif t in VOCAB:
            stack.append(("set",add("filter_"+VOCAB[t],[pop("set")],[t])))
        elif t in REL or t in {"same_"+k for k in LEX} or t in LEX:
            ref=add("unique",[pop("set")])
            if t in LEX:
                stack.append((t,add("query_"+t,[ref])))
            elif t in REL:
                stack.append(("set",add("relate",[ref],[t])))
            else:
                stack.append(("set",add(t,[ref])))
        elif t in ("union","intersect"):
            b,a=pop("set"),pop("set")
            stack.append(("set",add(t,[a,b])))
        elif t in ("count","exist"):
            stack.append(("integer" if t=="count" else "bool",add(t,[pop("set")])))
        elif t in ("lt","gt","eq"):
            kind=stack[-1][0] if stack else None
            if kind not in ["integer",*LEX] or t!="eq" and kind!="integer":
                raise ValueError("comparison")
            b,a=pop(kind),pop(kind)
            stack.append(("bool",add(dict(lt="less_than",gt="greater_than",eq="equal_"+kind)[t],[a,b])))
        elif t=="not" and i==len(tokens)-1 and stack and stack[-1][0]=="bool":
            negative=True
        else:
            raise ValueError("opcode")
    if len(stack)!=1 or stack[0][0]=="set" or len(steps)>64:
        raise ValueError("result")
    return steps,negative


def apply(program,scene):
    if program is None:
        return "refuse"
    steps,neg=program
    y=execute(scene["objects"],scene["relationships"],steps)
    if y is None:
        return None
    return {"yes":"no","no":"yes"}[y] if neg else y


def score(text,style,scene=None):
    state="syntax"
    try:
        if style=="direct":
            v=text.strip().lower().rstrip(".")
            if not re.fullmatch(r"[a-z]+|[0-9]{1,3}",v) or v not in {"yes","no","refuse",*VOCAB} and not v.isdigit():
                raise ValueError("answer")
            return v,"direct",None
        if style=="number":
            v=text.strip().replace(",","")
            if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?",v):
                raise ValueError("number")
            return str(Fraction(v)),"direct",None
        obj=decode(text,{"typed":["op","a","b"],"program":["p"],"math":["expr"]}[style])
        state="type"
        if style=="math":
            return arithmetic(obj["expr"]),"executed",None
        program=compile_request(obj,style)
        answer=apply(program,scene)
        return answer,"reference" if answer is None else "executed",program
    except ValueError as e:
        return None,state+":"+str(e),None
