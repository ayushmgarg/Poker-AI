"""
Texas Hold'em poker game state management.
"""

from typing import List, Optional, Dict, Tuple
from enum import Enum
import random

from src.game.card import Card, Deck
from src.game.player import Player
from src.game.hand_evaluator import HandEvaluator

class BettingRound(Enum):
    """Betting round stages."""
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"

class PokerGame:
    """Manages a 2-player Texas Hold'em game."""
    
    def __init__(self, player1: Player, player2: Player, 
                 small_blind: int = 10, big_blind: int = 20,
                 random_seed: Optional[int] = None):
        self.players = [player1, player2]
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.pot = 0
        self.community_cards: List[Card] = []
        self.deck = Deck(seed=random_seed)
        self.current_round = BettingRound.PREFLOP
        self.dealer_position = 0
        self.current_player_idx = 0
        self.min_raise = big_blind
        self.last_raise_amount = 0
        self.hand_history: List[Dict] = []
        self.random_seed = random_seed
        self.round_action_count = 0
        self.players_acted = set()  # Track which players have acted this round
        
        if random_seed is not None:
            random.seed(random_seed)
    
    def start_new_hand(self) -> None:
        self.deck.reset()
        for player in self.players:
            player.reset_for_new_hand()
        
        self.pot = 0
        self.community_cards = []
        self.current_round = BettingRound.PREFLOP
        self.min_raise = self.big_blind
        self.last_raise_amount = 0
        self.round_action_count = 0
        self.players_acted = set()
        
        self.dealer_position = 1 - self.dealer_position
        
        small_blind_player = self.players[self.dealer_position]
        big_blind_player = self.players[1 - self.dealer_position]
        
        sb_amount = small_blind_player.place_bet(self.small_blind)
        bb_amount = big_blind_player.place_bet(self.big_blind)
        self.pot += sb_amount + bb_amount
        
        for player in self.players:
            player.deal_hole_cards(self.deck.deal(2))
        
        self.current_player_idx = self.dealer_position
    
    def get_current_player(self) -> Player:
        return self.players[self.current_player_idx]
    
    def get_opponent(self, player_idx: int) -> Player:
        return self.players[1 - player_idx]
    
    def get_valid_actions(self, player: Player) -> List[str]:
        opponent = self.get_opponent(self.players.index(player))
        
        actions = ['fold']
        
        if player.current_bet == opponent.current_bet:
            actions.append('check')
        else:
            actions.append('call')
        
        call_amount = opponent.current_bet - player.current_bet
        if player.chips > call_amount:
            actions.append('raise')
        
        return actions
    
    def get_call_amount(self, player: Player) -> int:
        opponent = self.get_opponent(self.players.index(player))
        return max(0, opponent.current_bet - player.current_bet)
    
    def get_min_raise_amount(self, player: Player) -> int:
        call_amount = self.get_call_amount(player)
        return call_amount + max(self.min_raise, self.last_raise_amount)
    
    def process_action(self, player: Player, action: str, 
                       raise_amount: int = 0) -> Tuple[bool, str]:
        player_idx = self.players.index(player)
        
        if action == 'fold':
            player.fold()
            self.round_action_count += 1
            self.players_acted.add(player_idx)
            return (True, f"{player.name} folds")
        
        elif action == 'check':
            opponent = self.get_opponent(player_idx)
            if player.current_bet != opponent.current_bet:
                return (False, "Cannot check, must call or raise")
            self.round_action_count += 1
            self.players_acted.add(player_idx)
            return (True, f"{player.name} checks")
        
        elif action == 'call':
            call_amount = self.get_call_amount(player)
            if call_amount == 0:
                return (False, "Nothing to call, use check")
            
            actual_bet = player.place_bet(call_amount)
            self.pot += actual_bet
            self.round_action_count += 1
            self.players_acted.add(player_idx)
            
            if player.all_in:
                return (True, f"{player.name} calls {actual_bet} (all-in)")
            return (True, f"{player.name} calls {actual_bet}")
        
        elif action == 'raise':
            call_amount = self.get_call_amount(player)
            min_raise = self.get_min_raise_amount(player)
            
            if raise_amount < min_raise:
                return (False, f"Minimum raise is {min_raise}")
            
            if raise_amount > player.chips + player.current_bet:
                raise_amount = player.chips + player.current_bet
            
            total_to_bet = raise_amount - player.current_bet
            actual_bet = player.place_bet(total_to_bet)
            self.pot += actual_bet
            
            self.last_raise_amount = raise_amount - call_amount - player.current_bet + actual_bet
            self.round_action_count += 1
            self.players_acted.add(player_idx)
            # When someone raises, opponent needs to act again
            self.players_acted.discard(1 - player_idx)
            
            if player.all_in:
                return (True, f"{player.name} raises to {raise_amount} (all-in)")
            return (True, f"{player.name} raises to {raise_amount}")
        
        return (False, "Invalid action")
    
    def is_betting_round_complete(self) -> bool:
        active_players = [p for p in self.players if not p.folded]
        
        # If someone folded, round is complete
        if len(active_players) == 1:
            return True
        
        # Both players must have acted at least once
        if len(self.players_acted) < 2:
            return False
        
        # Check if all active players have matching bets or are all-in
        if all(p.current_bet == active_players[0].current_bet or p.all_in 
               for p in active_players):
            return True
        
        return False
    
    def advance_to_next_round(self) -> bool:
        for player in self.players:
            player.current_bet = 0
        
        # Reset tracking for new round
        self.round_action_count = 0
        self.players_acted = set()
        
        active_players = [p for p in self.players if not p.folded]
        if len(active_players) == 1:
            return False
        
        if self.current_round == BettingRound.PREFLOP:
            self.deck.deal(1)  # Burn card
            self.community_cards.extend(self.deck.deal(3))
            self.current_round = BettingRound.FLOP
        elif self.current_round == BettingRound.FLOP:
            self.deck.deal(1)  # Burn card
            self.community_cards.append(self.deck.deal_one())
            self.current_round = BettingRound.TURN
        elif self.current_round == BettingRound.TURN:
            self.deck.deal(1)  # Burn card
            self.community_cards.append(self.deck.deal_one())
            self.current_round = BettingRound.RIVER
        elif self.current_round == BettingRound.RIVER:
            self.current_round = BettingRound.SHOWDOWN
            return False
        
        self.current_player_idx = 1 - self.dealer_position
        return True
    
    def determine_winner(self) -> Tuple[Optional[Player], str]:
        active_players = [p for p in self.players if not p.folded]
        
        if len(active_players) == 1:
            winner = active_players[0]
            return (winner, f"{winner.name} wins (opponent folded)")
        
        evaluator = HandEvaluator()
        results = []
        
        for player in active_players:
            rank, tiebreakers, best_cards = evaluator.best_hand(
                player.hole_cards, 
                self.community_cards
            )
            results.append((player, rank, tiebreakers, best_cards))
        
        p1, rank1, tie1, cards1 = results[0]
        p2, rank2, tie2, cards2 = results[1]
        
        comparison = evaluator.compare_hands(rank1, tie1, rank2, tie2)
        
        if comparison > 0:
            winner = p1
            hand_name = evaluator.hand_rank_name(rank1)
            return (winner, f"{winner.name} wins with {hand_name}")
        elif comparison < 0:
            winner = p2
            hand_name = evaluator.hand_rank_name(rank2)
            return (winner, f"{winner.name} wins with {hand_name}")
        else:
            return (None, "Split pot")
    
    def award_pot(self, winner: Optional[Player]) -> None:
        if winner is None:
            split_amount = self.pot // 2
            for player in self.players:
                if not player.folded:
                    player.win_pot(split_amount)
        else:
            winner.win_pot(self.pot)
        
        self.pot = 0
    
    def get_game_state_for_player(self, player_idx: int) -> Dict:
        player = self.players[player_idx]
        opponent = self.get_opponent(player_idx)
        
        return {
            'player': {
                'name': player.name,
                'chips': player.chips,
                'hole_cards': player.hole_cards,
                'current_bet': player.current_bet,
                'folded': player.folded
            },
            'opponent': {
                'name': opponent.name,
                'chips': opponent.chips,
                'current_bet': opponent.current_bet,
                'folded': opponent.folded
            },
            'pot': self.pot,
            'community_cards': self.community_cards,
            'current_round': self.current_round.value,
            'min_raise': self.get_min_raise_amount(player),
            'call_amount': self.get_call_amount(player),
            'small_blind': self.small_blind,
            'big_blind': self.big_blind
        }