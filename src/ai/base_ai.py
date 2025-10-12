from abc import ABC, abstractmethod
from typing import Dict, Any, Callable, Optional

class BasePokerAI(ABC):
    """Abstract interface for poker AI strategies."""
    
    def __init__(self, name: str):
        self.name = name
        self.last_decision_meta: Dict[str, Any] = {}
        self.progress_callback: Optional[Callable[[str], None]] = None
    
    @abstractmethod
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def explain(self) -> str:
        pass
    
    def get_algorithm_name(self) -> str:
        return self.name
    
    def reset(self) -> None:
        self.last_decision_meta = {}
    
    def set_progress_callback(self, callback: Optional[Callable[[str], None]]) -> None:
        """Set callback function for progress updates."""
        self.progress_callback = callback
    
    def report_progress(self, message: str) -> None:
        """Report progress if callback is set."""
        if self.progress_callback:
            self.progress_callback(message)