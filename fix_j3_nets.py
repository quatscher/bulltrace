import pcbnew
board = pcbnew.GetBoard()

j3 = board.FindFootprintByReference("J3")
if j3 is None:
    j3 = board.FindFootprintByReference("J31")

if j3 is None:
    print("J3 not found")
else:
    net_sig_p = board.FindNet("SIG_P")
    net_sig_n = board.FindNet("SIG_N")
    if net_sig_p is None or net_sig_n is None:
        print("SIG_P or SIG_N net not found")
    else:
        for pad in j3.Pads():
            if pad.GetNumber() == "3":
                pad.SetNet(net_sig_p)
                print(f"J3 pad 3 -> SIG_P")
            elif pad.GetNumber() == "4":
                pad.SetNet(net_sig_n)
                print(f"J3 pad 4 -> SIG_N")
        pcbnew.Refresh()
        print("Done. Save with Ctrl+S.")
