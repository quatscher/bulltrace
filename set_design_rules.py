import pcbnew
board = pcbnew.GetBoard()
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = pcbnew.FromMM(0.15)
ds.m_ClearanceMin = pcbnew.FromMM(0.2)
ds.m_ViasMinSize = pcbnew.FromMM(0.6)
try:
    ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
except AttributeError:
    ds.m_ViasMinDrill = pcbnew.FromMM(0.3)
ds.m_ViasMinAnnularWidth = pcbnew.FromMM(0.15)
board.SetDesignSettings(ds)
pcbnew.Refresh()
print("Design rules set.")
