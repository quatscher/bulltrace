import pcbnew
import os

board = pcbnew.GetBoard()
pcb_path = board.GetFileName()
ses_path = pcb_path.replace('.kicad_pcb', '.ses')

if not os.path.exists(ses_path):
    print(f"SES not found: {ses_path}")
else:
    imported = False
    try:
        pcbnew.ImportSpecctraSession(ses_path)
        imported = True
    except (AttributeError, TypeError):
        pass

    if not imported:
        try:
            pcbnew.ImportSpecctraSession(board, ses_path)
            imported = True
        except (AttributeError, TypeError):
            pass

    if imported:
        board.Save(pcb_path)
        pcbnew.Refresh()
        print(f"SES imported from {ses_path}")
        print("Routes applied. Save with Ctrl+S if not already saved.")
    else:
        print("Import API not found — do it manually:")
        print("  File -> Import -> Specctra Session")
        print(f"  Select: {ses_path}")
