import random
from typing import List, Optional
from enum import Enum

class Suit(Enum):
    """Card suits."""
    HEARTS = '♥'
    DIAMONDS = '♦'
    CLUBS = '♣'
    SPADES = '♠'

class Rank(Enum):
    """Card ranks with numeric values."""
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14
    
    @property
    def symbol(self):
        symbols = {
            2: '2', 3: '3', 4: '4', 5: '5', 6: '6',
            7: '7', 8: '8', 9: '9', 10: 'T', 11: 'J',
            12: 'Q', 13: 'K', 14: 'A'
        }
        return symbols[self.value]

class Card:
    """Represents a single playing card."""
    
    def __init__(self, rank: Rank, suit: Suit):
        self.rank = rank
        self.suit = suit
    
    def __str__(self) -> str:
        return f"{self.rank.symbol}{self.suit.value}"
    
    def __repr__(self) -> str:
        return f"Card({self.rank.name}, {self.suit.name})"
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Card):
            return False
        return self.rank == other.rank and self.suit == other.suit
    
    def __hash__(self) -> int:
        return hash((self.rank, self.suit))
    
    def __lt__(self, other) -> bool:
        if not isinstance(other, Card):
            return NotImplemented
        return self.rank.value < other.rank.value
    
    def to_dict(self) -> dict:
        return {
            'rank': self.rank.name,
            'suit': self.suit.name
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Card':
        return cls(Rank[data['rank']], Suit[data['suit']])

class Deck:
    """Represents a standard 52-card deck."""
    
    def __init__(self, seed: Optional[int] = None):
        self.cards: List[Card] = []
        self.seed = seed
        self._initialize_deck()
        if seed is not None:
            random.seed(seed)
    
    def _initialize_deck(self) -> None:
        self.cards = [
            Card(rank, suit)
            for suit in Suit
            for rank in Rank
        ]
    
    def shuffle(self) -> None:
        random.shuffle(self.cards)
    
    def reset(self) -> None:
        self._initialize_deck()
        self.shuffle()
    
    def deal(self, count: int = 1) -> List[Card]:
        if count > len(self.cards):
            raise ValueError(f"Cannot deal {count} cards, only {len(self.cards)} remaining")
        
        dealt = self.cards[:count]
        self.cards = self.cards[count:]
        return dealt
    
    def deal_one(self) -> Card:
        return self.deal(1)[0]
    
    def remaining(self) -> int:
        return len(self.cards)
    
    def __len__(self) -> int:
        return len(self.cards)
    
    def __repr__(self) -> str:
        return f"Deck({len(self.cards)} cards remaining)"
