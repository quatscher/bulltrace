import pcbnew
board = pcbnew.GetBoard()

def mm(v): return pcbnew.FromMM(v)
def tomm(v): return pcbnew.ToMM(v)

fixed = []

# ── 1. Remove all BOOST_FB tracks I added (they short against U3) ─────────────
for t in list(board.GetTracks()):
    if not isinstance(t, pcbnew.PCB_TRACK): continue
    if t.GetNetname() != "/01_power_supply/BOOST_FB": continue
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    # My tracks were at Y≈22 and X≈9.825 — delete any BOOST_FB track near there
    if (abs(sy - 22) < 1 or abs(ey - 22) < 1 or
        abs(sx - 9.825) < 1 or abs(ex - 9.825) < 1):
        board.Remove(t)
        fixed.append(f"Removed BOOST_FB track ({sx:.2f},{sy:.2f})->({ex:.2f},{ey:.2f})")

# ── 2. Move overlapping bypass caps to clear their neighbours ─────────────────
moves = {
    # ref          new_x  new_y   reason
    "C_avdd_byp1": (58,   48),    # was (55,48), overlapped C_avdd1 at (53,47)
    "C_ref_byp1":  (65,   48),    # was (63,48), overlapped C_ref_bulk1 at (61,47)
    "C4":          (76,   15),    # was (76,18), overlapped U12 pad 2
    "C_byp_1u1":   (68,   48),    # was (66,48), overlapped U11.GND
    "R_iso1":      (51,   53),    # was (53,53), overlapped U10 courtyard
}

for ref, (nx, ny) in moves.items():
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        fp = board.FindFootprintByReference(ref + "1")
    if fp is None:
        fixed.append(f"NOT FOUND: {ref}")
        continue
    fp.SetPosition(pcbnew.VECTOR2I(mm(nx), mm(ny)))
    fixed.append(f"Moved {fp.GetReference()} to ({nx}, {ny})")

# ── 3. Assign AGND to D_tvs unused pads (SOT-353 pads 4 and 5) ───────────────
agnd_net = board.FindNet("AGND")
for ref in ["D_tvs_n1", "D_tvs_p1", "D_tvs_n", "D_tvs_p"]:
    fp = board.FindFootprintByReference(ref)
    if fp is None: continue
    for pad in fp.Pads():
        if pad.GetNumber() in ["4", "5"] and pad.GetNetname() == "":
            pad.SetNet(agnd_net)
            fixed.append(f"{ref} pad {pad.GetNumber()} assigned to AGND")

board.Save(board.GetFileName())
pcbnew.Refresh()
print(f"\nApplied {len(fixed)} fixes:")
for f in fixed:
    print(f"  {f}")
print("\nPress B to refill zones, then run DRC.")
