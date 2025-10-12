import json
import time
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

class GameLogger:
    """Logs poker games to JSON files."""
    
    def __init__(self, log_dir: str = "game_logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.current_log: Dict[str, Any] = {}
        self.hands: list = []
    
    def start_game(self, seed: Optional[int] = None):
        self.current_log = {
            'timestamp': datetime.now().isoformat(),
            'seed': seed,
            'hands': []
        }
    
    def log_hand(self, hand_data: Dict):
        self.current_log['hands'].append(hand_data)
    
    def save_game(self, filename: Optional[str] = None):
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"game_{timestamp}.json"
        
        filepath = self.log_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(self.current_log, f, indent=2, default=str)
        
        return filepath
    
    @staticmethod
    def load_game(filepath: str) -> Dict:
        with open(filepath, 'r') as f:
            return json.load(f)