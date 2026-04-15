"""
hand.py — Hand and DealerHand classes

Key algorithms:
  - Hand.score      : soft/hard ace scoring
  - Hand.is_soft    : detects whether an ace is counting as 11
  - DealerHand.should_hit : standard casino dealer AI
"""

from __future__ import annotations
from typing import Optional
from card import Card


class Hand:
    """
    A collection of cards held during one round.

    Ace scoring algorithm (soft vs. hard):
      1. Sum all card values (aces start as 11).
      2. Count how many aces are contributing 11 ("soft aces").
      3. While total > 21 and soft aces remain:
             subtract 10  (convert one ace from 11 → 1)
             decrement soft ace counter
      This gives the highest possible score that does not bust.
    """

    def __init__(self):
        self.cards: list[Card] = []

    # ── Mutators ──────────────────────────────────────────────────────────────

    def add_card(self, card: Card):
        self.cards.append(card)

    def clear(self):
        self.cards.clear()

    # ── Score ─────────────────────────────────────────────────────────────────

    @property
    def score(self) -> int:
        """Best possible total without busting (includes all cards, face-up or not)."""
        total      = sum(c.value for c in self.cards)
        soft_aces  = sum(1 for c in self.cards if c.is_ace)
        while total > 21 and soft_aces:
            total     -= 10
            soft_aces -= 1
        return total

    @property
    def visible_score(self) -> int:
        """Score counting ONLY face-up cards (used to display dealer's partial hand)."""
        total     = sum(c.value for c in self.cards if c.face_up)
        soft_aces = sum(1 for c in self.cards if c.face_up and c.is_ace)
        while total > 21 and soft_aces:
            total     -= 10
            soft_aces -= 1
        return total

    @property
    def is_soft(self) -> bool:
        """
        True when at least one ace is counting as 11 in the final score.
        Detected by comparing the best score against the minimum possible
        total (all aces as 1).
        """
        hard_total = sum(1 if c.is_ace else c.value for c in self.cards)
        return self.score > hard_total

    # ── State flags ───────────────────────────────────────────────────────────

    @property
    def is_blackjack(self) -> bool:
        """Natural blackjack: exactly 2 cards totalling 21."""
        return len(self.cards) == 2 and self.score == 21

    @property
    def is_bust(self) -> bool:
        return self.score > 21

    @property
    def can_split(self) -> bool:
        """Two cards of the same rank can be split into separate hands."""
        return len(self.cards) == 2 and self.cards[0].rank == self.cards[1].rank

    def __repr__(self):
        return f"Hand({self.cards}) = {self.score}"


class DealerHand(Hand):
    """
    The dealer's hand.  Inherits all scoring from Hand and adds:
      - reveal()      : flip the hole card face-up
      - upcard        : the dealer's visible card
      - should_hit    : standard casino hit/stand rule
    """

    def reveal(self):
        """Flip every face-down card face-up (reveals the hole card)."""
        for card in self.cards:
            card.face_up = True

    @property
    def upcard(self) -> Optional[Card]:
        """The dealer's first face-up card shown to players."""
        return next((c for c in self.cards if c.face_up), None)

    @property
    def should_hit(self) -> bool:
        """
        Casino dealer rules:
          • Hit on any total ≤ 16
          • Hit on soft 17  (e.g. Ace + 6)
          • Stand on hard 17 or any total ≥ 18
        """
        s = self.score
        return s < 17 or (s == 17 and self.is_soft)
