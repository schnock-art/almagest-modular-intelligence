import sys
import l_interface

if __name__=="__main__":
    command,*args=sys.argv[1:]
    if command=="l21":
        from l21 import main
        main(args)
    elif command in ("ask","language"):
        l_interface.main((["execute"] if command=="ask" else [])+args)
    else:
        from l_study import main
        main(command,args)
