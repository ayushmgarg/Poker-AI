import sys
import random
from src.gui.main_window import PokerGUI

def main():
    random.seed(42)
    app = PokerGUI()
    app.run()

if __name__ == "__main__":
    main()