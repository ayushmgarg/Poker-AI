"""
Expectiminimax AI with determinization for poker.
"""

import random
import time
from typing import Dict, Any, List, Tuple, Optional
from src.ai.base_ai import BasePokerAI
from src.game.card import Card, Rank, Suit
from src.game.hand_evaluator import HandEvaluator

class ExpectiminimaxAI(BasePokerAI):
    """Expectiminimax AI."""
    
    def __init__(self, name: str = "Expectiminimax AI",
                 max_depth: int = 3,
                 determinizations: int = 10):
        super().__init__(name)
        self.max_depth = max_depth
        self.determinizations = determinizations
        self.nodes_explored = 0
    
    def decide(self, game_state: Dict, timeout_seconds: float = 10.0) -> Dict[str, Any]:
        start_time = time.time()
        self.nodes_explored = 0
        
        player = game_state['player']
        call_amount = game_state['call_amount']
        min_raise = game_state['min_raise']
        community_cards = game_state['community_cards']
        
        possible_worlds = self._generate_determinizations(
            player['hole_cards'],
            community_cards,
            self.determinizations
        )

        # Fold is only a candidate when there is a bet to face; folding for free
        # (when a check is available) is always wrong.
        actions = ['fold', 'call', 'raise'] if call_amount > 0 else ['call', 'raise']
        action_values = {}

        for action in actions:
            total_value = 0
            worlds_evaluated = 0

            for i, opponent_cards in enumerate(possible_worlds):
                # Strict timeout check
                if time.time() - start_time > timeout_seconds * 0.85:
                    break

                # In this determinized world the opponent's cards are known, so
                # we can evaluate the actual showdown outcome.
                win = self._win_value(
                    player['hole_cards'], opponent_cards, community_cards
                )

                value = self._expectiminimax(
                    game_state['pot'], call_amount, min_raise, win,
                    action, depth=0
                )

                total_value += value
                worlds_evaluated += 1

                # Report progress every few determinizations
                if (i + 1) % 2 == 0 or i == len(possible_worlds) - 1:
                    progress = f"Determinization {i + 1}/{len(possible_worlds)} | Nodes: {self.nodes_explored:,}"
                    self.report_progress(progress)

            if worlds_evaluated > 0:
                action_values[action] = total_value / worlds_evaluated
            else:
                action_values[action] = 0
        best_action = max(action_values.items(), key=lambda x: x[1])[0]
        
        if best_action == 'raise':
            amount = min_raise
        elif best_action == 'call':
            amount = call_amount
        else:
            amount = 0
        
        elapsed = time.time() - start_time
        
        self.last_decision_meta = {
            'action': best_action,
            'nodes_explored': self.nodes_explored,
            'determinizations': len(possible_worlds),
            'time_elapsed': elapsed,
            'action_values': action_values
        }
        
        return {
            'action': best_action,
            'amount': amount,
            'meta': {},
            'reasoning': f'Expectiminimax chose {best_action} (value: {action_values[best_action]:.2f})'
        }
    
    def _generate_determinizations(self, my_cards: List[Card],
                                    community_cards: List[Card],
                                    count: int) -> List[List[Card]]:
        known_cards = set(my_cards + community_cards)
        
        unknown_cards = [
            Card(rank, suit)
            for rank in Rank
            for suit in Suit
            if Card(rank, suit) not in known_cards
        ]
        
        possible_hands = []
        for _ in range(count):
            random.shuffle(unknown_cards)
            possible_hands.append(unknown_cards[:2].copy())
        
        return possible_hands
    
    def _win_value(self, my_cards: List[Card], opponent_cards: List[Card],
                   community_cards: List[Card]) -> float:
        """Showdown outcome (1 win / 0.5 tie / 0 loss) for a determinized world.

        The board is completed with random cards when it is not yet the river;
        averaging over determinizations smooths the variance out.
        """
        evaluator = HandEvaluator()
        board = list(community_cards)

        if len(board) < 5:
            known = set(list(my_cards) + list(opponent_cards) + board)
            deck = [Card(rank, suit) for rank in Rank for suit in Suit
                    if Card(rank, suit) not in known]
            random.shuffle(deck)
            board = board + deck[:5 - len(board)]

        my_rank, my_tie, _ = evaluator.best_hand(list(my_cards), board)
        opp_rank, opp_tie, _ = evaluator.best_hand(list(opponent_cards), board)
        result = evaluator.compare_hands(my_rank, my_tie, opp_rank, opp_tie)

        return 1.0 if result > 0 else (0.5 if result == 0 else 0.0)

    def _expectiminimax(self, pot: int, call_amount: int, min_raise: int,
                        win: float, action: str, depth: int = 0) -> float:
        """Card-aware expected chip value of taking ``action`` in this world.

        MAX (us) already happens in ``decide`` across the candidate actions and
        the expectation is taken over determinized worlds; a raise expands one
        opponent MIN node (fold or call).
        """
        self.nodes_explored += 1

        if action == 'fold':
            # Forfeit the hand; further expectation is zero (pot is already sunk).
            return 0.0

        if action == 'call':
            if call_amount == 0:
                return win * pot
            return win * (pot + call_amount) - (1 - win) * call_amount

        # action == 'raise'
        extra = call_amount + min_raise
        new_pot = pot + call_amount + extra

        if depth >= self.max_depth:
            return win * new_pot - (1 - win) * extra

        # Opponent MIN node: fold (we take the current pot) or call (showdown).
        self.nodes_explored += 1
        opp_folds_value = pot + call_amount
        opp_calls_value = win * new_pot - (1 - win) * extra
        return min(opp_folds_value, opp_calls_value)
    
    def explain(self) -> str:
        meta = self.last_decision_meta
        
        explanation = "╔═══════════════════════════════════════╗\n"
        explanation += "║     EXPECTIMINIMAX SEARCH ANALYSIS    ║\n"
        explanation += "╚═══════════════════════════════════════╝\n\n"
        
        explanation += f"🔍 Search Parameters:\n"
        explanation += f"   Max depth: {self.max_depth} levels\n"
        explanation += f"   Nodes explored: {meta.get('nodes_explored', 0):,}\n"
        explanation += f"   Determinizations: {meta.get('determinizations', 0)}\n"
        explanation += f"   Time: {meta.get('time_elapsed', 0):.3f}s\n"
        
        if meta.get('nodes_explored', 0) > 0:
            nodes_per_sec = meta.get('nodes_explored', 0) / max(meta.get('time_elapsed', 0.001), 0.001)
            explanation += f"   Speed: {nodes_per_sec:,.0f} nodes/sec\n"
        
        values = meta.get('action_values', {})
        if values:
            explanation += f"\n📊 EXPECTED VALUES:\n"
            sorted_values = sorted(values.items(), key=lambda x: x[1], reverse=True)
            
            max_abs_val = max(abs(v) for v in values.values()) if values.values() else 1
            
            for action, value in sorted_values:
                percentage = (value / max_abs_val * 100) if max_abs_val > 0 else 0
                bar_length = int(abs(percentage) / 100 * 25)
                bar = '█' * bar_length + '░' * (25 - bar_length)
                
                icon = "🏆" if action == sorted_values[0][0] else "  "
                sign = '+' if value >= 0 else ''
                explanation += f"   {icon} {action.upper():8} {sign}{value:7.2f} [{bar}]\n"
            
            best_action = sorted_values[0][0]
            best_value = sorted_values[0][1]
            explanation += f"\n🎯 OPTIMAL ACTION: {best_action.upper()}\n"
            explanation += f"   Expected value: {best_value:+.2f}\n"
            
            if best_value > 0:
                explanation += f"   Status: ✅ Positive expectation\n"
            elif best_value < 0:
                explanation += f"   Status: ⚠️  Negative expectation\n"
            else:
                explanation += f"   Status: ➖ Neutral\n"
        
        return explanation