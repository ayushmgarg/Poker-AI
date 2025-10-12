import time

class Timer:
    """Simple countdown timer."""
    
    def __init__(self):
        self.start_time = 0
        self.duration = 0
        self.active = False
    
    def start(self, duration: float):
        self.start_time = time.time()
        self.duration = duration
        self.active = True
    
    def stop(self):
        self.active = False
    
    def remaining(self) -> float:
        if not self.active:
            return 0.0
        
        elapsed = time.time() - self.start_time
        remaining = self.duration - elapsed
        return max(0.0, remaining)
    
    def is_expired(self) -> bool:
        return self.active and self.remaining() <= 0