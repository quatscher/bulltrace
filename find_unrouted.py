import pcbnew
from collections import defaultdict

board = pcbnew.GetBoard()
connectivity = board.GetConnectivity()
connectivity.Update(board)

# Group all pads by net name
net_pads = defaultdict(list)
for fp in board.GetFootprints():
    for pad in fp.Pads():
        net = pad.GetNetname()
        if net and net != "":
            net_pads[net].append(pad)

unrouted = []
for net_name, pads in net_pads.items():
    if len(pads) < 2:
        continue
    # Get all pads reachable from first pad in this net
    connected = connectivity.GetConnectedPads(pads[0])
    connected_ids = set(id(p) for p in connected)
    for pad in pads[1:]:
        if id(pad) not in connected_ids:
            ref = pad.GetParentFootprint().GetReference()
            unrouted.append((net_name,
                             pads[0].GetParentFootprint().GetReference() + '.' + pads[0].GetNumber(),
                             ref + '.' + pad.GetNumber()))

if not unrouted:
    print("All nets fully connected — the 9 may be ground zone connections.")
    print("Press B to refill zones, then check DRC.")
else:
    print(f"{len(unrouted)} unrouted connection(s):")
    for net, a, b in sorted(unrouted):
        print(f"  {net:35s}  {a} -- {b}")
