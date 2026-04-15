"""
player.py — Player class

Manages the human player's chip balance, pending bets, and hands.
Supports up to MAX_HANDS hands created by splitting pairs.
"""

from card import Card
from hand import Hand


class Player:
    """
    Tracks chips, bets, and the list of active hands.

    After a split, self.hands may contain more than one Hand.
    self.active_index points to whichever hand is currently being played.
    """

    MAX_HANDS = 4   # Casino maximum number of split hands

    def __init__(self, starting_chips: int = 1000):
        self.chips:         int        = starting_chips
        self.hands:         list[Hand] = [Hand()]
        self.bets:          list[int]  = [0]
        self.insurance_bet: int        = 0
        self.active_index:  int        = 0

    # ── Accessors ─────────────────────────────────────────────────────────────

    @property
    def active_hand(self) -> Hand:
        return self.hands[self.active_index]

    @property
    def active_bet(self) -> int:
        return self.bets[self.active_index]

    # ── Betting ───────────────────────────────────────────────────────────────

    def add_to_bet(self, amount: int) -> bool:
        """Deduct 'amount' from chips and add it to the current bet."""
        if amount <= 0 or amount > self.chips:
            return False
        self.chips      -= amount
        self.bets[0]    += amount
        return True

    def clear_bet(self):
        """Return the pending bet back to the chip stack."""
        self.chips   += self.bets[0]
        self.bets[0]  = 0

    def place_insurance(self) -> bool:
        """
        Insurance side-bet costs half the original bet.
        Pays 2:1 if the dealer has blackjack.
        Returns False if the player cannot afford it.
        """
        cost = self.bets[0] // 2
        if cost == 0 or cost > self.chips:
            return False
        self.insurance_bet  = cost
        self.chips         -= cost
        return True

    # ── In-round actions ──────────────────────────────────────────────────────

    def double_down(self) -> bool:
        """
        Double the active bet (player will receive exactly one more card).
        Returns False if the player cannot afford it.
        """
        bet = self.active_bet
        if bet > self.chips:
            return False
        self.chips                      -= bet
        self.bets[self.active_index]    *= 2
        return True

    def split(self, deck) -> bool:
        """
        Split the active hand's two matching cards into two separate hands.
        Each hand immediately receives one new card from the deck.

        Algorithm:
          1. Remove the second card from the active hand → move to new_hand.
          2. Insert new_hand into self.hands right after the current hand.
          3. Deal one card to each hand (active + new).
          4. Deduct the same bet amount for the new hand.

        Returns False if the hand cannot be split or chips are insufficient.
        """
        hand = self.active_hand
        if not hand.can_split or len(self.hands) >= self.MAX_HANDS:
            return False
        bet = self.active_bet
        if bet > self.chips:
            return False

        self.chips -= bet               # Pay for the second hand

        # Move the second card out into a brand-new hand
        new_hand = Hand()
        new_hand.add_card(hand.cards.pop(1))

        # Insert next to the current hand so play order stays sequential
        idx = self.active_index + 1
        self.hands.insert(idx, new_hand)
        self.bets.insert(idx, bet)

        # Each split hand gets one fresh card immediately
        hand.add_card(deck.deal())
        new_hand.add_card(deck.deal())

        return True

    def advance_hand(self) -> bool:
        """
        Move to the next split hand.
        Returns True if there is a next hand to play, False if all are done.
        """
        if self.active_index < len(self.hands) - 1:
            self.active_index += 1
            return True
        return False

    def collect(self, amount: int):
        """Add winnings (or a returned bet) to the chip stack."""
        self.chips += amount

    # ── Reset helpers ─────────────────────────────────────────────────────────

    def reset_hands(self):
        """
        Clear hands for a fresh deal while keeping the current bet.
        Called just before cards are dealt — the bet was already set.
        """
        current_bet         = self.bets[0]
        self.hands          = [Hand()]
        self.bets           = [current_bet]
        self.insurance_bet  = 0
        self.active_index   = 0

    def reset_round(self):
        """
        Fully reset for a new betting round — clears hands AND bets.
        Called after a round ends and we return to the betting phase.
        """
        self.hands          = [Hand()]
        self.bets           = [0]
        self.insurance_bet  = 0
        self.active_index   = 0
