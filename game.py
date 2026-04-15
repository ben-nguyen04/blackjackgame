"""
game.py — Game state machine

The blackjack round progresses through these states in order:

    BETTING → (deal) → INSURANCE? → PLAYER_TURN → DEALER_TURN → ROUND_OVER
                                                                      ↓
                                                                  BETTING  (next round)
                                                                  GAME_OVER (no chips)

All game rules and payouts live here.  The UI only calls the public methods
and reads public properties — it never modifies game state directly.
"""

from enum import Enum, auto

from card import Deck
from hand import DealerHand
from player import Player


class State(Enum):
    BETTING     = auto()   # Player is placing their bet
    INSURANCE   = auto()   # Dealer shows Ace — insurance offered
    PLAYER_TURN = auto()   # Player chooses hit / stand / double / split
    DEALER_TURN = auto()   # Dealer reveals hole card and plays to completion
    ROUND_OVER  = auto()   # Results displayed; waiting for "New Round"
    GAME_OVER   = auto()   # Player has $0; waiting for restart


class Outcome(Enum):
    """Result label shown for each hand at the end of a round."""
    BLACKJACK = "Blackjack! 3:2"
    WIN       = "Win!"
    PUSH      = "Push"
    LOSE      = "Lose"
    BUST      = "Bust!"


class Game:
    """
    Central game controller.

    Public interface (called by UI):
        deal()                  — start a round
        take_insurance(yes)     — respond to insurance offer
        hit() / stand()         — basic player actions
        double_down() / split() — advanced player actions
        new_round()             — prepare the next round
        restart()               — reset after GAME_OVER

    Readable properties:
        can_split / can_double / can_insure
        state / message / results
    """

    def __init__(self):
        self.deck    = Deck(num_decks=6)
        self.player  = Player(starting_chips=1000)
        self.dealer  = DealerHand()
        self.state   = State.BETTING
        self.results: list[Outcome] = []
        self.message = "Place your bet to begin."

    # ══════════════════════════════════════════════════════════════════════════
    # Public API
    # ══════════════════════════════════════════════════════════════════════════

    def deal(self):
        """Transition BETTING → deal cards."""
        if self.state != State.BETTING or self.player.bets[0] == 0:
            return
        self.player.reset_hands()   # Clears old cards, preserves the bet
        self.dealer.clear()
        self._deal_initial()
        self._after_deal()

    def take_insurance(self, yes: bool):
        """Player responds to the insurance offer (INSURANCE state only)."""
        if self.state != State.INSURANCE:
            return
        if yes:
            self.player.place_insurance()   # Silently fails if not enough chips

        # Check for dealer blackjack using the true (hidden) score.
        # Hand.score always sums all cards regardless of face_up status,
        # so this is the "peek" used in real casinos.
        if self.dealer.is_blackjack:
            self.dealer.reveal()
            self._resolve_insurance(yes)
        else:
            # Dealer does not have blackjack — normal play continues.
            # Player may still have blackjack and win outright.
            if self.player.active_hand.is_blackjack:
                self._start_dealer_turn()
            else:
                self.state   = State.PLAYER_TURN
                self.message = "Your turn!"

    def hit(self):
        if self.state != State.PLAYER_TURN:
            return
        self.player.active_hand.add_card(self.deck.deal())
        if self.player.active_hand.is_bust:
            self.message = "Bust!"
            self._on_hand_finished()

    def stand(self):
        if self.state != State.PLAYER_TURN:
            return
        self._on_hand_finished()

    def double_down(self):
        """Double the bet, take exactly one card, then auto-stand."""
        if self.state != State.PLAYER_TURN or not self.can_double:
            return
        if not self.player.double_down():
            self.message = "Not enough chips to double down."
            return
        self.player.active_hand.add_card(self.deck.deal())
        if self.player.active_hand.is_bust:
            self.message = "Bust after double!"
        self._on_hand_finished()    # Always move on (only one card allowed)

    def split(self):
        if self.state != State.PLAYER_TURN or not self.can_split:
            return
        if not self.player.split(self.deck):
            self.message = "Not enough chips to split."

    def new_round(self):
        """Return to BETTING for the next round."""
        if self.player.chips == 0:
            self.state   = State.GAME_OVER
            self.message = "Out of chips! Press Restart."
            return
        self.player.reset_round()
        self.dealer.clear()
        self.results = []
        self.message = "Place your bet."
        self.state   = State.BETTING

    def restart(self):
        """Reset everything after GAME_OVER."""
        self.player  = Player(starting_chips=1000)
        self.dealer  = DealerHand()
        self.results = []
        self.message = "Place your bet to begin."
        self.state   = State.BETTING

    # ══════════════════════════════════════════════════════════════════════════
    # UI-readable properties
    # ══════════════════════════════════════════════════════════════════════════

    @property
    def can_split(self) -> bool:
        return (self.state == State.PLAYER_TURN
                and self.player.active_hand.can_split
                and len(self.player.hands) < Player.MAX_HANDS
                and self.player.chips >= self.player.active_bet)

    @property
    def can_double(self) -> bool:
        return (self.state == State.PLAYER_TURN
                and len(self.player.active_hand.cards) == 2
                and self.player.chips >= self.player.active_bet)

    @property
    def can_insure(self) -> bool:
        return (self.state == State.INSURANCE
                and self.player.chips >= self.player.bets[0] // 2)

    # ══════════════════════════════════════════════════════════════════════════
    # Private helpers
    # ══════════════════════════════════════════════════════════════════════════

    def _deal_initial(self):
        """
        Standard casino deal order:
          player card 1 (face-up)  →  dealer upcard (face-up)
          player card 2 (face-up)  →  dealer hole card (face-DOWN)
        """
        self.player.active_hand.add_card(self.deck.deal())

        upcard = self.deck.deal()
        upcard.face_up = True
        self.dealer.add_card(upcard)

        self.player.active_hand.add_card(self.deck.deal())

        hole = self.deck.deal()
        hole.face_up = False          # Hidden until dealer's turn
        self.dealer.add_card(hole)

    def _after_deal(self):
        """
        Immediately after the initial deal, decide the next state.

        Insurance  — only offered when the dealer's upcard is an Ace.
        Peek       — if the dealer's upcard is a 10-value card, we silently
                     check for dealer blackjack (Hand.score includes hidden cards).
                     This matches the real-casino 'peek' that ends the round early.
        """
        upcard = self.dealer.upcard

        if upcard and upcard.is_ace:
            self.state   = State.INSURANCE
            self.message = "Dealer shows Ace — take insurance? (costs ½ bet)"
            return

        # Peek: check for dealer BJ before players act (includes 10-value upcards)
        if self.player.active_hand.is_blackjack or self.dealer.is_blackjack:
            self._start_dealer_turn()
            return

        self.state   = State.PLAYER_TURN
        self.message = "Your turn!"

    def _on_hand_finished(self):
        """
        Called after each individual hand completes (stand, bust, or double).
        If split hands remain, advance to the next one; otherwise start dealer turn.
        """
        if self.player.advance_hand():
            self.message = "Next hand…"
        else:
            self._start_dealer_turn()

    def _start_dealer_turn(self):
        """Reveal the hole card and run the dealer's hit/stand algorithm."""
        self.state = State.DEALER_TURN
        self.dealer.reveal()
        while self.dealer.should_hit:
            self.dealer.add_card(self.deck.deal())
        self._settle()

    def _resolve_insurance(self, took_insurance: bool):
        """
        Payout when dealer actually has blackjack.
        Insurance pays 2:1 on the insurance bet.
        Each player hand that is NOT also a blackjack loses its original bet.
        """
        if took_insurance:
            # Return the insurance stake plus 2× winnings = 3× insurance_bet
            self.player.collect(self.player.insurance_bet * 3)

        self.results = []
        for i, hand in enumerate(self.player.hands):
            if hand.is_blackjack:
                self.player.collect(self.player.bets[i])   # Push — return bet
                self.results.append(Outcome.PUSH)
            else:
                self.results.append(Outcome.LOSE)           # Bet already deducted

        self.state   = State.ROUND_OVER
        self.message = "Dealer has Blackjack!"

    def _settle(self):
        """
        Compare every player hand to the dealer and pay out accordingly.

        Payout table:
          Player bust              → lose
          Player blackjack (no d.) → win 3:2  (bet × 2.5 returned)
          Dealer blackjack (no p.) → lose
          Dealer bust / p.score>d  → win 1:1  (bet × 2 returned)
          Tie                      → push      (bet returned)
          p.score < d.score        → lose
        """
        self.results = []
        d_score = self.dealer.score
        d_bj    = self.dealer.is_blackjack
        d_bust  = self.dealer.is_bust

        for i, hand in enumerate(self.player.hands):
            bet = self.player.bets[i]

            if hand.is_bust:
                outcome = Outcome.BUST

            elif hand.is_blackjack and not d_bj:
                self.player.collect(int(bet * 2.5))     # 3:2 payout
                outcome = Outcome.BLACKJACK

            elif d_bj and not hand.is_blackjack:
                outcome = Outcome.LOSE

            elif d_bust or hand.score > d_score:
                self.player.collect(bet * 2)            # Even money
                outcome = Outcome.WIN

            elif hand.score == d_score:
                self.player.collect(bet)                # Return original bet
                outcome = Outcome.PUSH

            else:
                outcome = Outcome.LOSE

            self.results.append(outcome)

        # Summary message
        wins   = {Outcome.WIN, Outcome.BLACKJACK}
        losses = {Outcome.LOSE, Outcome.BUST}
        if   all(r in wins   for r in self.results): self.message = "You win!"
        elif all(r in losses for r in self.results): self.message = "Dealer wins."
        elif all(r == Outcome.PUSH for r in self.results): self.message = "Push — bet returned."
        else: self.message = "Mixed results."

        self.state = State.ROUND_OVER
