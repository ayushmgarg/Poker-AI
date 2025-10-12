from typing import List
from src.game.card import Card

class Player:
    """Represents a poker player."""
    
    def __init__(self, name: str, chips: int, is_ai: bool = False):
        self.name = name
        self.chips = chips
        self.is_ai = is_ai
        self.hole_cards: List[Card] = []
        self.current_bet = 0
        self.folded = False
        self.all_in = False
    
    def deal_hole_cards(self, cards: List[Card]) -> None:
        if len(cards) != 2:
            raise ValueError("Must deal exactly 2 hole cards")
        self.hole_cards = cards
    
    def reset_for_new_hand(self) -> None:
        self.hole_cards = []
        self.current_bet = 0
        self.folded = False
        self.all_in = False
    
    def place_bet(self, amount: int) -> int:
        actual_bet = min(amount, self.chips)
        self.chips -= actual_bet
        self.current_bet += actual_bet
        
        if self.chips == 0:
            self.all_in = True
        
        return actual_bet
    
    def fold(self) -> None:
        self.folded = True
    
    def win_pot(self, amount: int) -> None:
        self.chips += amount
    
    def can_bet(self, amount: int) -> bool:
        return self.chips >= amount
    
    def __str__(self) -> str:
        return f"{self.name} ({'AI' if self.is_ai else 'Human'}): {self.chips} chips"
    
    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'chips': self.chips,
            'is_ai': self.is_ai,
            'hole_cards': [c.to_dict() for c in self.hole_cards],
            'current_bet': self.current_bet,
            'folded': self.folded,
            'all_in': self.all_in
        }