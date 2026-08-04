import sys
import random
import ctypes
from src.gui.main_window import PokerGUI

def main():
    if sys.platform.startswith("win"):
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    random.seed(42)
    app = PokerGUI()
    app.run()

if __name__ == "__main__":
    main()
