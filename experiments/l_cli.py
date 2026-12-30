import sys
import l_interface

if __name__=="__main__":
    command,*args=sys.argv[1:]
    if command=="language" and args[:1]==["l4d"]:
        from ld_cli import main
        main(args[1:])
    elif command=="language" and args[:1]==["l4c1"]:
        from rc_cli import main
        main(args[1:])
    elif command=="language" and args[:1]==["l4c"]:
        from lc_cli import main
        main(args[1:])
    elif command=="language" and args[:1]==["l4b"]:
        from lb_cli import main
        main(args[1:])
    elif command=="language" and args[:1]==["l4a"]:
        from ling_cli import main
        main(args[1:])
    elif command=="integrate":
        from x_cli import main
        main(args)
    elif command in ("capability","school"):
        from sk_cli import main
        main(command,args)
    elif command in ("intention","composition"):
        from f34_cli import main
        main(command,args)
    elif command=="invariant":
        from a43_cli import main
        main(args)
    elif command in ("concept","variation"):
        from f12_cli import main
        main(command,args)
    elif command=="knowledge":
        from k1_cli import main
        main(args)
    elif command=="analogy":
        from a42_cli import main
        main(args)
    elif command=="development":
        from d32_cli import main
        main(args)
    elif command=="environment" and args and args[0] in ("persistence","drift","curiosity","history"):
        from b31_cli import main
        main(args[1:] if args[0]=="persistence" else args)
    elif command=="environment":
        from env_cli import main
        main(args)
    elif command in ("i3","i4") or command=="imagine" and args and (args[0] in ("explain","budget","calibrate","gallery") or args[0].lower().rstrip(".")=="draw a recursive geometric garden"):
        from j_cli import main
        main(args)
    elif command in ("imagine","i1","i2") or command=="draw" and args[:1]==["--selected"]:
        from i_cli import main
        main(command,args)
    elif command in ("o1","draw","output") or command=="ask" and "--out" in args:
        if command in ("ask","draw") and args and args[0].lower().startswith("highlight "):
            from art_overlay import overlay
            try:
                overlay(args)
            except (ValueError,OSError,KeyError) as exc:
                raise SystemExit(f"O1 refused: {exc}")
        else:
            from o1_cli import main
            main(command,args)
    elif command=="ask" and "--image" in args:
        from l3_ground import main
        main(args)
    elif command in ("l22","l3"):
        from l23 import main
        main(command,args)
    elif command=="l21":
        from l21 import main
        main(args)
    elif command=="language" and args[:1] in (["compare"],["trace"]):
        from l21_trace import compare
        compare(args[1:])
    elif command in ("ask","language"):
        l_interface.main((["execute"] if command=="ask" else [])+args)
    else:
        from l_study import main
        main(command,args)
