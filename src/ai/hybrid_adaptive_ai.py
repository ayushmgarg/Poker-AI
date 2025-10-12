"""
Hybrid Adaptive AI - A unique poker AI that combines multiple strategies
and adapts based on game situation and opponent behavior.

Strategy: Dynamically switches between aggressive, conservative, and balanced
play styles based on chip stack, position, and perceived opponent patterns.
"""

import random
import time
from typing import Dict, Any, List
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Rank, Suit, Deck
from src.game.hand_evaluator import HandEvaluator

class PlayStyle:
    """Different play styles the AI can adopt."""
    AGGRESSIVE = "aggressive"      # Raise frequently, bluff more
    CONSERVATIVE = "conservative"  # Fold weak hands, value bet strong hands
    BALANCED = "balanced"          # Standard GTO-ish approach
    EXPLOITATIVE = "exploitative"  # Adapt based on opponent patterns

class HybridAdaptiveAI(BasePokerAI):
    """
    Hybrid Adaptive AI - Your Custom Algorithm
    
    Key Innovation: Combines multiple strategies and adapts dynamically:
    1. Tracks opponent patterns (aggression, fold frequency)
    2. Adjusts play style based on chip stack and position
    3. Uses Monte Carlo for probability + Rule-based for decisions
    4. Implements psychological pressure tactics
    5. Has a "mood" system that affects decision-making
    """
    
    def __init__(self, name: str = "Hybrid Adaptive AI"):
        super().__init__(name)
        
        # Opponent modeling
        self.opponent_actions = []  # Track opponent history
        self.opponent_aggression = 0.5  # 0=passive, 1=aggressive
        self.opponent_fold_rate = 0.5
        self.hands_played = 0
        
        # Adaptive parameters
        self.current_style = PlayStyle.BALANCED
        self.confidence_level = 0.5  # Affects bluffing
        self.tilt_factor = 0.0  # Goes up when losing, affects decisions
        
        # Psychological tactics
        self.last_action = None
        self.consecutive_raises = 0
        self.bluff_success_rate = 0.5
        self.total_bluffs = 0
        self.successful_bluffs = 0
        
        # Performance tracking
        self.chips_history = [1000]  # Track chip changes
        self.winning_streak = 0
        self.losing_streak = 0
        
        # Style performance tracking
        self.style_performance = {
            'aggressive': {'wins': 0, 'losses': 0, 'hands': 0},
            'conservative': {'wins': 0, 'losses': 0, 'hands': 0},
            'balanced': {'wins': 0, 'losses': 0, 'hands': 0},
            'exploitative': {'wins': 0, 'losses': 0, 'hands': 0}
        }
        
        # Hand history for analysis
        self.hand_history = []
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()
        
        player = game_state['player']
        opponent = game_state['opponent']
        pot = game_state['pot']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        community_cards = game_state['community_cards']
        current_round = game_state['current_round']
        
        self.hands_played += 1
        
        # Step 1: Adapt play style based on situation
        self._adapt_play_style(player, opponent, current_round)
        
        # Step 2: Calculate hand strength (like Monte Carlo but faster)
        hand_strength = self._calculate_adaptive_hand_strength(
            player['hole_cards'],
            community_cards,
            current_round
        )
        
        # Step 3: Get win probability estimate
        win_prob = self._quick_win_probability(
            player['hole_cards'],
            community_cards,
            current_round
        )
        
        # Step 4: Calculate pot odds
        pot_odds = 0.0
        if call_amount > 0:
            pot_odds = call_amount / (pot + call_amount)
        
        # Step 5: Analyze opponent pattern
        opponent_read = self._read_opponent()
        
        # Step 6: Make adaptive decision
        decision = self._make_adaptive_decision(
            hand_strength,
            win_prob,
            pot_odds,
            call_amount,
            min_raise,
            player['chips'],
            opponent['chips'],
            current_round,
            opponent_read
        )
        
        elapsed = time.time() - start_time
        
        # Track this action
        self.last_action = decision['action']
        if decision['action'] == 'raise':
            self.consecutive_raises += 1
        else:
            self.consecutive_raises = 0
        
        # Update metadata for explanation
        self.last_decision_meta = {
            'action': decision['action'],
            'hand_strength': hand_strength,
            'win_probability': win_prob,
            'pot_odds': pot_odds,
            'play_style': self.current_style,
            'opponent_read': opponent_read,
            'confidence': self.confidence_level,
            'tilt_factor': self.tilt_factor,
            'reasoning': decision['reasoning'],
            'time_elapsed': elapsed,
            'hands_played': self.hands_played,
            'chip_stack': player['chips'],
            'opponent_chips': opponent['chips']
        }
        
        return decision
    
    def _adapt_play_style(self, player: Dict, opponent: Dict, current_round: str):
        """Dynamically adjust play style based on situation."""
        my_chips = player['chips']
        opp_chips = opponent['chips']
        total_chips = my_chips + opp_chips
        
        # Chip stack based adaptation
        if my_chips < total_chips * 0.3:
            # Short stack - play aggressive or fold
            self.current_style = PlayStyle.AGGRESSIVE
            self.confidence_level = 0.7
        elif my_chips > total_chips * 0.7:
            # Big stack - apply pressure
            self.current_style = PlayStyle.AGGRESSIVE
            self.confidence_level = 0.8
        elif self.opponent_aggression > 0.7:
            # Opponent is aggressive - play tighter
            self.current_style = PlayStyle.CONSERVATIVE
            self.confidence_level = 0.4
        elif self.opponent_fold_rate > 0.6:
            # Opponent folds a lot - exploit it
            self.current_style = PlayStyle.EXPLOITATIVE
            self.confidence_level = 0.9
        else:
            # Default balanced
            self.current_style = PlayStyle.BALANCED
            self.confidence_level = 0.5
        
        # Tilt adjustment (lose streaks make you more conservative)
        if self.losing_streak > 2:
            self.tilt_factor = min(0.5, self.losing_streak * 0.1)
            self.confidence_level -= self.tilt_factor
        elif self.winning_streak > 2:
            self.confidence_level += min(0.2, self.winning_streak * 0.05)
    
    def _calculate_adaptive_hand_strength(self, hole_cards: List[Card],
                                          community_cards: List[Card],
                                          current_round: str) -> float:
        """Hybrid hand strength calculation."""
        if current_round == 'preflop':
            return self._preflop_strength(hole_cards)
        
        evaluator = HandEvaluator()
        
        if len(community_cards) < 3:
            return self._preflop_strength(hole_cards)
        
        # Get current made hand
        all_cards = hole_cards + community_cards
        while len(all_cards) < 7:
            all_cards.append(Card(Rank.TWO, Suit.HEARTS))
        
        rank, tiebreakers, best_cards = evaluator.best_hand(
            hole_cards[:2],
            community_cards + all_cards[len(hole_cards) + len(community_cards):]
        )
        
        strength_map = {
            1: 0.15,  # High card
            2: 0.35,  # Pair
            3: 0.55,  # Two pair
            4: 0.70,  # Three of a kind
            5: 0.80,  # Straight
            6: 0.85,  # Flush
            7: 0.90,  # Full house
            8: 0.95,  # Four of a kind
            9: 0.98,  # Straight flush
            10: 1.0   # Royal flush
        }
        
        base_strength = strength_map.get(rank, 0.15)
        
        # Adjust for potential draws
        if len(community_cards) < 5:
            draw_bonus = self._calculate_draw_potential(hole_cards, community_cards)
            base_strength += draw_bonus * 0.1
        
        return min(1.0, base_strength)
    
    def _calculate_draw_potential(self, hole_cards: List[Card],
                                  community_cards: List[Card]) -> float:
        """Calculate potential for flush/straight draws."""
        all_cards = hole_cards + community_cards
        
        # Check flush draw
        suit_counts = {}
        for card in all_cards:
            suit_counts[card.suit] = suit_counts.get(card.suit, 0) + 1
        
        max_suit_count = max(suit_counts.values()) if suit_counts else 0
        flush_potential = max(0, (max_suit_count - 2) / 3.0)  # 4 of same suit = high potential
        
        # Check straight draw (simplified)
        ranks = sorted([card.rank.value for card in all_cards])
        straight_potential = 0
        for i in range(len(ranks) - 1):
            if ranks[i+1] - ranks[i] <= 2:  # Connected or gap
                straight_potential += 0.2
        
        return min(1.0, flush_potential + straight_potential)
    
    def _quick_win_probability(self, hole_cards: List[Card],
                               community_cards: List[Card],
                               current_round: str) -> float:
        """Fast win probability estimate (hybrid of Monte Carlo and heuristics)."""
        if current_round == 'preflop':
            return self._preflop_win_estimate(hole_cards)
        
        if len(community_cards) < 3:
            return self._preflop_win_estimate(hole_cards)
        
        # Run quick simulation (fewer iterations than pure Monte Carlo)
        known_cards = set(hole_cards + community_cards)
        unknown_cards = [
            Card(rank, suit)
            for rank in Rank
            for suit in Suit
            if Card(rank, suit) not in known_cards
        ]
        
        wins = 0
        simulations = 100  # Quick estimate
        evaluator = HandEvaluator()
        
        for _ in range(simulations):
            random.shuffle(unknown_cards)
            
            cards_needed = 5 - len(community_cards)
            simulated_community = community_cards + unknown_cards[:cards_needed]
            opponent_cards = unknown_cards[cards_needed:cards_needed + 2]
            
            my_rank, my_tie, _ = evaluator.best_hand(hole_cards, simulated_community)
            opp_rank, opp_tie, _ = evaluator.best_hand(opponent_cards, simulated_community)
            
            result = evaluator.compare_hands(my_rank, my_tie, opp_rank, opp_tie)
            
            if result >= 0:
                wins += 1
        
        return wins / simulations
    
    def _preflop_strength(self, hole_cards: List[Card]) -> float:
        """Preflop hand strength evaluation."""
        if len(hole_cards) != 2:
            return 0.3
        
        card1, card2 = hole_cards
        rank1, rank2 = card1.rank.value, card2.rank.value
        high_rank = max(rank1, rank2)
        low_rank = min(rank1, rank2)
        is_pair = rank1 == rank2
        is_suited = card1.suit == card2.suit
        
        if is_pair:
            if high_rank >= 13:  # QQ+
                return 0.90
            elif high_rank >= 10:  # TT-JJ
                return 0.80
            else:
                return 0.55 + (high_rank - 2) * 0.02
        
        if high_rank == 14:  # Ace
            if low_rank >= 11:  # AK, AQ, AJ
                return 0.75 if is_suited else 0.70
            elif low_rank >= 9:
                return 0.60 if is_suited else 0.55
            else:
                return 0.50 if is_suited else 0.45
        
        if high_rank >= 11 and low_rank >= 10:  # Broadway cards
            return 0.65 if is_suited else 0.60
        
        if is_suited and abs(rank1 - rank2) <= 3:  # Suited connectors
            return 0.55
        
        return 0.40
    
    def _preflop_win_estimate(self, hole_cards: List[Card]) -> float:
        """Quick preflop win estimate."""
        strength = self._preflop_strength(hole_cards)
        # Convert strength to win probability (rough approximation)
        return min(0.85, strength * 0.9 + 0.1)
    
    def _read_opponent(self) -> str:
        """Analyze opponent patterns and return a read."""
        if len(self.opponent_actions) < 3:
            return "Insufficient data"
        
        if self.opponent_aggression > 0.7:
            if self.opponent_fold_rate < 0.3:
                return "Maniac (aggressive, never folds)"
            else:
                return "Aggressive (raises often)"
        elif self.opponent_aggression < 0.3:
            if self.opponent_fold_rate > 0.6:
                return "Tight-Passive (plays few hands)"
            else:
                return "Calling Station (passive, doesn't fold)"
        else:
            return "Balanced (standard play)"
    
    def _make_adaptive_decision(self, hand_strength: float, win_prob: float,
                                pot_odds: float, call_amount: int, min_raise: int,
                                my_chips: int, opp_chips: int, current_round: str,
                                opponent_read: str) -> Dict[str, Any]:
        """The magic happens here - adaptive decision making."""
        
        # Base decision on win probability vs pot odds
        equity_edge = win_prob - pot_odds if pot_odds > 0 else win_prob - 0.3
        
        # Adjust for play style
        if self.current_style == PlayStyle.AGGRESSIVE:
            # Raise more often
            raise_threshold = 0.55 - self.confidence_level * 0.15
            bluff_chance = 0.15 + self.confidence_level * 0.1
        elif self.current_style == PlayStyle.CONSERVATIVE:
            # Only bet strong hands
            raise_threshold = 0.75
            bluff_chance = 0.02
        elif self.current_style == PlayStyle.EXPLOITATIVE:
            # Exploit opponent tendencies
            if "Tight" in opponent_read:
                # Bluff more against tight players
                raise_threshold = 0.50
                bluff_chance = 0.25
            elif "Maniac" in opponent_read:
                # Value bet more, bluff less
                raise_threshold = 0.70
                bluff_chance = 0.05
            else:
                raise_threshold = 0.60
                bluff_chance = 0.10
        else:  # BALANCED
            raise_threshold = 0.65
            bluff_chance = 0.08
        
        # Decision logic
        if call_amount == 0:
            # We can check
            if hand_strength >= raise_threshold:
                raise_amount = min(min_raise, my_chips)
                return {
                    'action': 'raise' if raise_amount > 0 else 'check',
                    'amount': raise_amount,
                    'meta': {},
                    'reasoning': f'{self.current_style.upper()} style: Strong hand ({hand_strength:.1%}) - betting for value'
                }
            elif random.random() < bluff_chance and my_chips >= min_raise:
                # Psychological bluff
                return {
                    'action': 'raise',
                    'amount': min_raise,
                    'meta': {},
                    'reasoning': f'{self.current_style.upper()} style: Bluff attempt (confidence: {self.confidence_level:.1%})'
                }
            else:
                return {
                    'action': 'check',
                    'amount': 0,
                    'meta': {},
                    'reasoning': f'Checking with {hand_strength:.1%} strength'
                }
        else:
            # We need to call or raise
            # Check if we should fold
            if equity_edge < -0.15 and hand_strength < 0.35:
                return {
                    'action': 'fold',
                    'amount': 0,
                    'meta': {},
                    'reasoning': f'Folding: Hand strength {hand_strength:.1%} < threshold, equity edge: {equity_edge:+.1%}'
                }
            
            # Check if we should raise
            if hand_strength >= raise_threshold and equity_edge > 0.1:
                raise_amount = min(min_raise, my_chips)
                if raise_amount > call_amount:
                    return {
                        'action': 'raise',
                        'amount': raise_amount,
                        'meta': {},
                        'reasoning': f'{self.current_style.upper()}: Strong hand ({hand_strength:.1%}), win prob {win_prob:.1%} >> pot odds {pot_odds:.1%}'
                    }
            
            # Bluff raise (psychological warfare)
            if random.random() < bluff_chance * 0.5 and my_chips >= min_raise:
                raise_amount = min(min_raise, my_chips)
                if raise_amount > call_amount:
                    return {
                        'action': 'raise',
                        'amount': raise_amount,
                        'meta': {},
                        'reasoning': f'Bluff raise: Applying pressure on opponent ({opponent_read})'
                    }
            
            # Call if profitable
            if equity_edge > -0.05:
                return {
                    'action': 'call',
                    'amount': call_amount,
                    'meta': {},
                    'reasoning': f'Calling: Win prob {win_prob:.1%} vs pot odds {pot_odds:.1%}, edge: {equity_edge:+.1%}'
                }
            
            # Default fold
            return {
                'action': 'fold',
                'amount': 0,
                'meta': {},
                'reasoning': f'Folding: Unprofitable call (edge: {equity_edge:+.1%})'
            }
        
    def update_bluff_tracking(self, bluff_succeeded: bool):
        """Track bluff success rate."""
        if bluff_succeeded:
            self.successful_bluffs += 1
            self.bluff_success_rate = min(0.9, self.bluff_success_rate * 0.8 + 0.2)
        else:
            self.bluff_success_rate = max(0.1, self.bluff_success_rate * 0.8)
    
    def update_style_performance(self, won: bool):
        """Update performance stats for current style."""
        style = self.current_style
        if won:
            self.style_performance[style]['wins'] += 1
        else:
            self.style_performance[style]['losses'] += 1
    
    def get_best_performing_style(self) -> str:
        """Return the style with best win rate."""
        best_style = 'balanced'
        best_rate = 0.0
        
        for style, stats in self.style_performance.items():
            total = stats['wins'] + stats['losses']
            if total >= 3:  # Need at least 3 hands
                win_rate = stats['wins'] / total
                if win_rate > best_rate:
                    best_rate = win_rate
                    best_style = style
        
        return best_style
    
    def explain(self) -> str:
        """Generate detailed explanation of decision."""
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║     HYBRID ADAPTIVE AI ANALYSIS       ║\n"
        explanation += "║         (Your Custom Algorithm)       ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        # Current state
        explanation += f"🎮 GAME STATE:\n"
        explanation += f"   Hands played: {meta.get('hands_played', 0)}\n"
        explanation += f"   My chips: ${meta.get('chip_stack', 0)}\n"
        explanation += f"   Opponent chips: ${meta.get('opponent_chips', 0)}\n"
        
        # Adaptive strategy
        explanation += f"\n🎯 ADAPTIVE STRATEGY:\n"
        explanation += f"   Current style: {meta.get('play_style', 'N/A').upper()}\n"
        explanation += f"   Confidence level: {meta.get('confidence', 0):.1%}\n"
        
        if meta.get('tilt_factor', 0) > 0:
            explanation += f"   ⚠️  Tilt factor: {meta.get('tilt_factor', 0):.1%} (on losing streak)\n"
        
        # Opponent read
        opponent_read = meta.get('opponent_read', 'Unknown')
        explanation += f"\n🔍 OPPONENT ANALYSIS:\n"
        explanation += f"   Read: {opponent_read}\n"
        explanation += f"   Aggression: {self.opponent_aggression:.1%}\n"
        explanation += f"   Fold rate: {self.opponent_fold_rate:.1%}\n"
        
        # Hand analysis
        hand_strength = meta.get('hand_strength', 0)
        win_prob = meta.get('win_probability', 0)
        
        explanation += f"\n🃏 HAND EVALUATION:\n"
        explanation += f"   Hand strength: {hand_strength:.1%}\n"
        
        bar_length = int(hand_strength * 30)
        bar = '█' * bar_length + '░' * (30 - bar_length)
        explanation += f"   [{bar}]\n"
        
        explanation += f"   Win probability: {win_prob:.1%}\n"
        
        # Pot odds comparison
        pot_odds = meta.get('pot_odds', 0)
        if pot_odds > 0:
            explanation += f"\n💰 POT ODDS:\n"
            explanation += f"   Required equity: {pot_odds:.1%}\n"
            explanation += f"   Our equity: {win_prob:.1%}\n"
            
            edge = win_prob - pot_odds
            if edge > 0.1:
                explanation += f"   ✅ Strong edge: +{edge:.1%}\n"
            elif edge > 0:
                explanation += f"   ⚠️  Marginal edge: +{edge:.1%}\n"
            else:
                explanation += f"   ❌ Negative edge: {edge:.1%}\n"
        
        # Decision
        explanation += f"\n🎲 FINAL DECISION:\n"
        explanation += f"   Action: {meta.get('action', 'N/A').upper()}\n"
        explanation += f"   Time: {meta.get('time_elapsed', 0):.3f}s\n"
        
        explanation += f"\n💭 REASONING:\n"
        explanation += f"   {meta.get('reasoning', 'N/A')}\n"
        
        return explanation