import random
import time
from typing import Dict, Any, List
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Rank
from src.game.hand_evaluator import HandEvaluator, HandRank

class RuleBasedAI(BasePokerAI):
    """Rule-based poker AI."""
    
    def __init__(self, name: str = "Rule-Based AI", config: Dict = None):
        super().__init__(name)
        
        self.config = {
            'bluff_frequency': 0.05,
            'weak_fold_threshold': 0.3,
            'medium_call_threshold': 0.5,
            'strong_raise_threshold': 0.7,
            'premium_reraise_threshold': 0.85,
            'pot_odds_margin': 0.1
        }
        
        if config:
            self.config.update(config)
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()
        
        player = game_state['player']
        opponent = game_state['opponent']
        pot = game_state['pot']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        community_cards = game_state['community_cards']
        current_round = game_state['current_round']
        
        hand_strength = self._calculate_hand_strength(
            player['hole_cards'], 
            community_cards,
            current_round
        )
        
        pot_odds = 0.0
        if call_amount > 0:
            pot_odds = call_amount / (pot + call_amount)
        
        decision = self._make_decision(
            hand_strength, 
            pot_odds,
            call_amount,
            min_raise,
            player['chips'],
            current_round
        )
        
        elapsed = time.time() - start_time
        
        # IMPORTANT: Always set last_decision_meta BEFORE returning
        self.last_decision_meta = {
            'hand_strength': hand_strength,
            'pot_odds': pot_odds,
            'call_amount': call_amount,
            'decision_logic': decision['reasoning'],
            'action': decision['action'],
            'time_elapsed': elapsed,
            'pot': pot,
            'current_round': current_round
        }
        
        return decision
    def _calculate_hand_strength(self, hole_cards: List[Card], 
                                  community_cards: List[Card],
                                  current_round: str) -> float:
        if current_round == 'preflop':
            return self._preflop_strength(hole_cards)
        
        evaluator = HandEvaluator()
        
        if len(community_cards) < 3:
            return self._preflop_strength(hole_cards)
        
        all_cards = hole_cards + community_cards
        
        while len(all_cards) < 7:
            all_cards.append(Card(Rank.TWO, list(card.suit for card in hole_cards)[0]))
        
        rank, tiebreakers, best_cards = evaluator.best_hand(
            hole_cards[:2], 
            community_cards + all_cards[len(hole_cards) + len(community_cards):]
        )
        
        strength_map = {
            HandRank.HIGH_CARD: 0.2,
            HandRank.PAIR: 0.35,
            HandRank.TWO_PAIR: 0.55,
            HandRank.THREE_OF_KIND: 0.7,
            HandRank.STRAIGHT: 0.8,
            HandRank.FLUSH: 0.85,
            HandRank.FULL_HOUSE: 0.9,
            HandRank.FOUR_OF_KIND: 0.95,
            HandRank.STRAIGHT_FLUSH: 0.98,
            HandRank.ROYAL_FLUSH: 1.0
        }
        
        return strength_map.get(rank, 0.2)
    
    def _preflop_strength(self, hole_cards: List[Card]) -> float:
        if len(hole_cards) != 2:
            return 0.3
        
        card1, card2 = hole_cards
        rank1, rank2 = card1.rank.value, card2.rank.value
        
        high_rank = max(rank1, rank2)
        low_rank = min(rank1, rank2)
        is_pair = rank1 == rank2
        is_suited = card1.suit == card2.suit
        
        if is_pair:
            if high_rank >= 13:
                return 0.95
            elif high_rank >= 11:
                return 0.85
            elif high_rank >= 9:
                return 0.75
            else:
                return 0.55 + (high_rank - 2) * 0.02
        
        if high_rank == 14:
            if low_rank >= 11:
                return 0.8 if is_suited else 0.75
            elif low_rank >= 9:
                return 0.65 if is_suited else 0.55
            else:
                return 0.5 if is_suited else 0.4
        
        if high_rank >= 11 and low_rank >= 10:
            return 0.7 if is_suited else 0.6
        
        if is_suited and abs(rank1 - rank2) <= 2:
            return 0.55
        
        return 0.35
    
    def _make_decision(self, hand_strength: float, pot_odds: float,
                       call_amount: int, min_raise: int, 
                       chips: int, current_round: str) -> Dict[str, Any]:
        
        if random.random() < self.config['bluff_frequency']:
            if chips >= min_raise:
                return {
                    'action': 'raise',
                    'amount': min_raise,
                    'meta': {},
                    'reasoning': 'Bluffing (random)'
                }
        
        if call_amount == 0:
            if hand_strength >= self.config['strong_raise_threshold']:
                raise_amount = min(min_raise, chips)
                return {
                    'action': 'raise' if raise_amount > 0 else 'check',
                    'amount': raise_amount,
                    'meta': {},
                    'reasoning': f'Strong hand ({hand_strength:.2f}) - betting for value'
                }
            else:
                return {
                    'action': 'check',
                    'amount': 0,
                    'meta': {},
                    'reasoning': f'Moderate hand ({hand_strength:.2f}) - checking'
                }
        
        equity_needed = pot_odds
        equity_margin = self.config['pot_odds_margin']
        
        if hand_strength >= self.config['premium_reraise_threshold']:
            raise_amount = min(min_raise, chips)
            return {
                'action': 'raise' if raise_amount > call_amount else 'call',
                'amount': raise_amount if raise_amount > call_amount else call_amount,
                'meta': {},
                'reasoning': f'Premium hand ({hand_strength:.2f}) - raising'
            }
        
        if hand_strength >= self.config['strong_raise_threshold']:
            if hand_strength > equity_needed + equity_margin:
                return {
                    'action': 'call',
                    'amount': call_amount,
                    'meta': {},
                    'reasoning': f'Strong hand ({hand_strength:.2f}) > pot odds ({pot_odds:.2f})'
                }
        
        if hand_strength >= self.config['medium_call_threshold']:
            if hand_strength > equity_needed - equity_margin:
                return {
                    'action': 'call',
                    'amount': call_amount,
                    'meta': {},
                    'reasoning': f'Medium hand ({hand_strength:.2f}), acceptable pot odds'
                }
        
        return {
            'action': 'fold',
            'amount': 0,
            'meta': {},
            'reasoning': f'Weak hand ({hand_strength:.2f}) or poor pot odds ({pot_odds:.2f})'
        }
    
    def explain(self) -> str:
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║      RULE-BASED HEURISTIC ANALYSIS    ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        strength = meta.get('hand_strength', 0)
        explanation += f"🎴 HAND STRENGTH: {strength:.1%}\n"
        
        # Visual strength bar
        bar_length = int(strength * 30)
        bar = '█' * bar_length + '░' * (30 - bar_length)
        explanation += f"   [{bar}]\n\n"
        
        # Strength category with emoji
        if strength >= 0.85:
            category = "💎 PREMIUM"
            color_desc = "Monster hand"
        elif strength >= 0.7:
            category = "✨ STRONG"
            color_desc = "Very good hand"
        elif strength >= 0.5:
            category = "📊 MEDIUM"
            color_desc = "Playable hand"
        elif strength >= 0.3:
            category = "⚠️  WEAK"
            color_desc = "Marginal hand"
        else:
            category = "❌ VERY WEAK"
            color_desc = "Poor hand"
        
        explanation += f"   Category: {category}\n"
        explanation += f"   Assessment: {color_desc}\n"
        
        pot_odds = meta.get('pot_odds', 0)
        call_amount = meta.get('call_amount', 0)
        
        if pot_odds > 0:
            explanation += f"\n💰 POT ODDS ANALYSIS:\n"
            explanation += f"   Required equity: {pot_odds:.1%}\n"
            explanation += f"   Hand strength:   {strength:.1%}\n"
            explanation += f"   Call amount:     ${call_amount}\n"
            explanation += f"   Pot size:        ${meta.get('pot', 0)}\n"
            
            diff = strength - pot_odds
            if diff > 0.1:
                explanation += f"   ✅ Edge: +{diff:.1%} (STRONG CALL)\n"
            elif diff > 0:
                explanation += f"   ⚠️  Edge: +{diff:.1%} (Marginal call)\n"
            else:
                explanation += f"   ❌ Edge: {diff:.1%} (Should fold)\n"
        
        explanation += f"\n🎯 DECISION:\n"
        explanation += f"   Action: {meta.get('action', 'N/A').upper()}\n"
        explanation += f"   Round: {meta.get('current_round', 'N/A')}\n"
        explanation += f"   Time: {meta.get('time_elapsed', 0):.3f}s\n"
        explanation += f"\n💭 Reasoning:\n   {meta.get('decision_logic', 'N/A')}\n"
        
        return explanation
