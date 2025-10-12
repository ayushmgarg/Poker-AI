from typing import List, Tuple
from collections import Counter
from itertools import combinations
from enum import IntEnum

from src.game.card import Card, Rank

class HandRank(IntEnum):
    """Hand rankings in poker."""
    HIGH_CARD = 1
    PAIR = 2
    TWO_PAIR = 3
    THREE_OF_KIND = 4
    STRAIGHT = 5
    FLUSH = 6
    FULL_HOUSE = 7
    FOUR_OF_KIND = 8
    STRAIGHT_FLUSH = 9
    ROYAL_FLUSH = 10

class HandEvaluator:
    """Evaluates poker hands."""
    
    @staticmethod
    def evaluate_hand(cards: List[Card]) -> Tuple[HandRank, List[int]]:
        if len(cards) != 5:
            raise ValueError("Must evaluate exactly 5 cards")
        
        sorted_cards = sorted(cards, key=lambda c: c.rank.value, reverse=True)
        
        is_flush = len(set(c.suit for c in cards)) == 1
        is_straight, straight_high = HandEvaluator._is_straight(sorted_cards)
        
        rank_counts = Counter(c.rank.value for c in cards)
        counts_sorted = sorted(rank_counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
        
        if is_flush and is_straight and straight_high == 14:
            return (HandRank.ROYAL_FLUSH, [14])
        
        if is_flush and is_straight:
            return (HandRank.STRAIGHT_FLUSH, [straight_high])
        
        if counts_sorted[0][1] == 4:
            quad_rank = counts_sorted[0][0]
            kicker = counts_sorted[1][0]
            return (HandRank.FOUR_OF_KIND, [quad_rank, kicker])
        
        if counts_sorted[0][1] == 3 and counts_sorted[1][1] == 2:
            trips = counts_sorted[0][0]
            pair = counts_sorted[1][0]
            return (HandRank.FULL_HOUSE, [trips, pair])
        
        if is_flush:
            values = [c.rank.value for c in sorted_cards]
            return (HandRank.FLUSH, values)
        
        if is_straight:
            return (HandRank.STRAIGHT, [straight_high])
        
        if counts_sorted[0][1] == 3:
            trips = counts_sorted[0][0]
            kickers = sorted([counts_sorted[1][0], counts_sorted[2][0]], reverse=True)
            return (HandRank.THREE_OF_KIND, [trips] + kickers)
        
        if counts_sorted[0][1] == 2 and counts_sorted[1][1] == 2:
            high_pair = max(counts_sorted[0][0], counts_sorted[1][0])
            low_pair = min(counts_sorted[0][0], counts_sorted[1][0])
            kicker = counts_sorted[2][0]
            return (HandRank.TWO_PAIR, [high_pair, low_pair, kicker])
        
        if counts_sorted[0][1] == 2:
            pair = counts_sorted[0][0]
            kickers = sorted([counts_sorted[i][0] for i in range(1, 4)], reverse=True)
            return (HandRank.PAIR, [pair] + kickers)
        
        values = [c.rank.value for c in sorted_cards]
        return (HandRank.HIGH_CARD, values)
    
    @staticmethod
    def _is_straight(sorted_cards: List[Card]) -> Tuple[bool, int]:
        values = [c.rank.value for c in sorted_cards]
        
        if values[0] - values[4] == 4 and len(set(values)) == 5:
            return (True, values[0])
        
        if values == [14, 5, 4, 3, 2]:
            return (True, 5)
        
        return (False, 0)
    
    @staticmethod
    def best_hand(hole_cards: List[Card], community_cards: List[Card]) -> Tuple[HandRank, List[int], List[Card]]:
        all_cards = hole_cards + community_cards
        
        if len(all_cards) != 7:
            raise ValueError(f"Expected 7 cards total, got {len(all_cards)}")
        
        best_rank = HandRank.HIGH_CARD
        best_tiebreakers = []
        best_cards = []
        
        for five_cards in combinations(all_cards, 5):
            rank, tiebreakers = HandEvaluator.evaluate_hand(list(five_cards))
            
            if (rank > best_rank or 
                (rank == best_rank and tiebreakers > best_tiebreakers)):
                best_rank = rank
                best_tiebreakers = tiebreakers
                best_cards = list(five_cards)
        
        return (best_rank, best_tiebreakers, best_cards)
    
    @staticmethod
    def compare_hands(hand1_rank: HandRank, hand1_tiebreakers: List[int],
                     hand2_rank: HandRank, hand2_tiebreakers: List[int]) -> int:
        if hand1_rank > hand2_rank:
            return 1
        elif hand1_rank < hand2_rank:
            return -1
        else:
            if hand1_tiebreakers > hand2_tiebreakers:
                return 1
            elif hand1_tiebreakers < hand2_tiebreakers:
                return -1
            else:
                return 0
    
    @staticmethod
    def hand_rank_name(rank: HandRank) -> str:
        names = {
            HandRank.HIGH_CARD: "High Card",
            HandRank.PAIR: "Pair",
            HandRank.TWO_PAIR: "Two Pair",
            HandRank.THREE_OF_KIND: "Three of a Kind",
            HandRank.STRAIGHT: "Straight",
            HandRank.FLUSH: "Flush",
            HandRank.FULL_HOUSE: "Full House",
            HandRank.FOUR_OF_KIND: "Four of a Kind",
            HandRank.STRAIGHT_FLUSH: "Straight Flush",
            HandRank.ROYAL_FLUSH: "Royal Flush"
        }
        return names[rank]

