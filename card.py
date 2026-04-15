"""
card.py — Card and Deck classes

Key algorithms:
  - Card.value   : maps rank → blackjack point value
  - Deck.shuffle : Fisher-Yates (Knuth) O(n) uniform shuffle
"""

import random


class Card:
    """Represents a single playing card with a suit, rank, and face direction."""

    SUITS = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    _SYMBOLS = {'Hearts': '♥', 'Diamonds': '♦', 'Clubs': '♣', 'Spades': '♠'}

    def __init__(self, suit: str, rank: str):
        self.suit    = suit
        self.rank    = rank
        self.face_up = True        # False = hole card (hidden)

    # ── Value ─────────────────────────────────────────────────────────────────

    @property
    def value(self) -> int:
        """
        Blackjack point value for this card.
        Face cards (J/Q/K) = 10.  Ace = 11 (Hand.score handles the soft/hard logic).
        """
        if self.rank in ('J', 'Q', 'K'):
            return 10
        if self.rank == 'A':
            return 11            # Treated as 11 until Hand needs to reduce it
        return int(self.rank)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @property
    def is_ace(self) -> bool:
        return self.rank == 'A'

    @property
    def is_red(self) -> bool:
        """Hearts and Diamonds are rendered in red."""
        return self.suit in ('Hearts', 'Diamonds')

    @property
    def symbol(self) -> str:
        """Unicode suit symbol (♥ ♦ ♣ ♠)."""
        return self._SYMBOLS[self.suit]

    def flip(self):
        self.face_up = not self.face_up

    def __repr__(self):
        return f"{self.rank}{self.symbol}"


class Deck:
    """
    A multi-deck shoe used in casino blackjack (default: 6 decks = 312 cards).

    Shuffle algorithm — Fisher-Yates (Knuth):
      For i from n-1 down to 1:
          pick a random j in [0, i]
          swap cards[i] ↔ cards[j]
      This guarantees every permutation is equally likely in O(n) time.

    The shoe reshuffles automatically when fewer than 25 % of cards remain,
    mimicking the physical 'cut card' used in real casinos.
    """

    def __init__(self, num_decks: int = 6):
        self.num_decks = num_decks
        self._cut_threshold = int(num_decks * 52 * 0.25)
        self.cards: list[Card] = []
        self._build_and_shuffle()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _build_and_shuffle(self):
        """Create a fresh set of cards and shuffle them."""
        self.cards = [
            Card(suit, rank)
            for _ in range(self.num_decks)
            for suit in Card.SUITS
            for rank in Card.RANKS
        ]
        self._fisher_yates_shuffle()

    def _fisher_yates_shuffle(self):
        cards = self.cards
        for i in range(len(cards) - 1, 0, -1):
            j = random.randint(0, i)
            cards[i], cards[j] = cards[j], cards[i]

    # ── Public ────────────────────────────────────────────────────────────────

    def deal(self) -> Card:
        """Return the top card; reshuffle if below the cut threshold."""
        if len(self.cards) <= self._cut_threshold:
            self._build_and_shuffle()
        return self.cards.pop()

    @property
    def count(self) -> int:
        return len(self.cards)
