"""
ui.py — Casino-style Pygame UI

Visual design:
  - Dark floor background
  - Wooden table border → gold ring → green felt (nested ellipses)
  - Table inscriptions in the centre felt (between dealer and player zones)
  - Red card backs with white oval (standard casino style)
  - Circular chip buttons for betting
  - Dark rounded action buttons
  - Balance badge top-left
  - Deck stack top-right
"""

import sys
import pygame

from game import Game, State, Outcome

# ── Colours ───────────────────────────────────────────────────────────────────
BG         = ( 20,  12,   5)   # Dark floor
WOOD       = ( 85,  42,   8)
WOOD_LIT   = (115,  60,  18)
GOLD       = (218, 165,  32)
FELT       = ( 33,  84,  33)
FELT_SH    = ( 24,  65,  24)   # Felt shadow ring
WHITE      = (255, 255, 255)
BLACK      = (  0,   0,   0)
RED        = (205,  25,  25)
GRAY       = (130, 130, 130)
CARD_BACK  = (170,  18,  18)   # Red card back

# Chip colours (casino standard)
CHIP_COL = {5: (210,30,30), 25: (30,140,55), 100: (25,25,25), 500: (115,20,155)}

# ── Layout ────────────────────────────────────────────────────────────────────
WIN_W, WIN_H   = 1100, 720
CARD_W, CARD_H = 78, 116
OVERLAP        = 46

DEALER_Y  = 82    # Top of dealer cards
PLAYER_Y  = 365   # Top of player cards
BAR_Y     = 630   # Dark bottom bar starts here

FPS = 60


# ── Widget classes ────────────────────────────────────────────────────────────

class Chip:
    """A circular chip button used in the betting phase."""

    def __init__(self, cx, cy, r, value):
        self.cx, self.cy, self.r = cx, cy, r
        self.value   = value
        self.color   = CHIP_COL.get(value, GRAY)
        self.enabled = True

    def draw(self, surf, font):
        col = self.color if self.enabled else (55, 55, 55)
        cx, cy, r = self.cx, self.cy, self.r
        pygame.draw.circle(surf, col,   (cx, cy), r)
        pygame.draw.circle(surf, WHITE, (cx, cy), r,     3)
        pygame.draw.circle(surf, WHITE, (cx, cy), r - 8, 1)
        lbl = font.render(f"${self.value}", True, WHITE)
        surf.blit(lbl, lbl.get_rect(center=(cx, cy)))

    def hit(self, event) -> bool:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1 or not self.enabled:
            return False
        dx, dy = event.pos[0] - self.cx, event.pos[1] - self.cy
        return dx*dx + dy*dy <= self.r*self.r


class Button:
    """A rounded rectangular button (gold accent or plain dark)."""

    def __init__(self, rect, label: str, gold=False):
        self.rect    = pygame.Rect(rect)
        self.label   = label
        self.gold    = gold
        self.enabled = True

    def draw(self, surf, font):
        if not self.enabled:
            bg, border, fg = (48,48,48), (90,90,90), GRAY
        elif self.rect.collidepoint(pygame.mouse.get_pos()):
            bg     = (105, 78, 12) if self.gold else (72, 72, 72)
            border = GOLD if self.gold else WHITE
            fg     = WHITE
        else:
            bg     = (72, 52, 8) if self.gold else (48, 48, 48)
            border = GOLD if self.gold else (155, 155, 155)
            fg     = WHITE

        pygame.draw.rect(surf, bg,     self.rect, border_radius=24)
        pygame.draw.rect(surf, border, self.rect, 2, border_radius=24)
        txt = font.render(self.label, True, fg)
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def hit(self, event) -> bool:
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.enabled
                and self.rect.collidepoint(event.pos))


# ── Main UI ───────────────────────────────────────────────────────────────────

class UI:
    """
    All rendering and event handling.
    Delegates every game decision to Game.
    """

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Blackjack")
        self.clock  = pygame.time.Clock()
        self.game   = Game()

        self.f_big   = pygame.font.SysFont("Arial", 32, bold=True)
        self.f_title = pygame.font.SysFont("Arial", 26, bold=True)
        self.f_body  = pygame.font.SysFont("Arial", 21)
        self.f_small = pygame.font.SysFont("Arial", 14)
        self.f_card  = pygame.font.SysFont("Arial", 17, bold=True)
        self.f_suit  = pygame.font.SysFont("Arial", 28)
        self.f_chip  = pygame.font.SysFont("Arial", 12, bold=True)
        self.f_hud   = pygame.font.SysFont("Arial", 19, bold=True)

        self._build_widgets()

    # ── Widget setup ──────────────────────────────────────────────────────────

    def _build_widgets(self):
        bh  = 46
        mid = BAR_Y + (WIN_H - BAR_Y - bh) // 2   # Vertical centre of bar

        # Chips (left side of bar)
        cy   = BAR_Y + (WIN_H - BAR_Y) // 2
        cr   = 27
        gap  = 66
        ox   = 68
        self.chips = [Chip(ox + i*gap, cy, cr, v) for i, v in enumerate([5, 25, 100, 500])]

        # Clear / Deal  (right of chips)
        rx = ox + 4*gap + 12
        self.btn_clr  = Button((rx,      mid, 88, bh), "Clear", gold=True)
        self.btn_deal = Button((rx + 98, mid, 88, bh), "Deal",  gold=True)

        # Action buttons  (right-aligned)
        bw, sp = 118, 10
        ax = WIN_W - (4*bw + 3*sp) - 30
        self.btn_hit    = Button((ax,            mid, bw, bh), "Hit")
        self.btn_stand  = Button((ax+bw+sp,      mid, bw, bh), "Stand")
        self.btn_double = Button((ax+(bw+sp)*2,  mid, bw, bh), "Double Down")
        self.btn_split  = Button((ax+(bw+sp)*3,  mid, bw, bh), "Split")

        # Insurance
        iw, ig = 158, 10
        ix = (WIN_W - (2*iw + ig)) // 2
        self.btn_ins_y = Button((ix,        mid, iw, bh), "Take Insurance", gold=True)
        self.btn_ins_n = Button((ix+iw+ig,  mid, iw, bh), "No Thanks")

        # Navigation
        self.btn_next    = Button(((WIN_W-160)//2, mid, 160, bh), "New Round", gold=True)
        self.btn_restart = Button(((WIN_W-160)//2, mid, 160, bh), "Restart",   gold=True)

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                self._handle(event)
            self._draw()
            pygame.display.flip()
            self.clock.tick(FPS)

    # ── Input ─────────────────────────────────────────────────────────────────

    def _handle(self, event):
        g, s = self.game, self.game.state

        if s == State.BETTING:
            for c in self.chips:
                if c.hit(event): g.player.add_to_bet(c.value)
            if self.btn_clr.hit(event):  g.player.clear_bet()
            if self.btn_deal.hit(event): g.deal()

        elif s == State.INSURANCE:
            if self.btn_ins_y.hit(event): g.take_insurance(True)
            if self.btn_ins_n.hit(event): g.take_insurance(False)

        elif s == State.PLAYER_TURN:
            if self.btn_hit.hit(event):    g.hit()
            if self.btn_stand.hit(event):  g.stand()
            if self.btn_double.hit(event): g.double_down()
            if self.btn_split.hit(event):  g.split()

        elif s == State.ROUND_OVER:
            if self.btn_next.hit(event): g.new_round()

        elif s == State.GAME_OVER:
            if self.btn_restart.hit(event): g.restart()

    # ══════════════════════════════════════════════════════════════════════════
    # Drawing
    # ══════════════════════════════════════════════════════════════════════════

    def _draw(self):
        self.screen.fill(BG)
        self._draw_table()
        self._draw_deck()
        self._draw_dealer_area()
        self._draw_player_area()
        self._draw_bar()
        self._draw_balance()
        self._draw_message()

    # ── Table ─────────────────────────────────────────────────────────────────

    def _draw_table(self):
        """Three concentric ellipses: wood → gold ring → green felt."""
        # Wood border
        wood = pygame.Rect(25, 32, WIN_W - 50, BAR_Y - 20)
        pygame.draw.ellipse(self.screen, WOOD,    wood)
        pygame.draw.ellipse(self.screen, WOOD_LIT, wood, 7)

        # Gold ring
        gold = wood.inflate(-20, -20)
        pygame.draw.ellipse(self.screen, GOLD, gold)

        # Felt
        felt = gold.inflate(-14, -14)
        pygame.draw.ellipse(self.screen, FELT_SH, felt)
        pygame.draw.ellipse(self.screen, FELT, felt.inflate(-6, -6))

        # ── Table inscriptions (centre of felt between dealer & player zones) ──
        cx = WIN_W // 2
        lines = [
            (self.f_big,   "BLACKJACK  PAYS  3  TO  2",  GOLD),
            (self.f_small, "DEALER  STANDS  ON  17",      WHITE),
            (self.f_body,  "INSURANCE  PAYS  2  TO  1",   GOLD),
        ]
        y = 226
        for font, text, color in lines:
            s = font.render(text, True, color)
            self.screen.blit(s, s.get_rect(center=(cx, y)))
            y += s.get_height() + 8

    # ── Deck stack ────────────────────────────────────────────────────────────

    def _draw_deck(self):
        """Visual card-stack in the top-right of the table."""
        bx, by = WIN_W - 148, 62
        dw, dh = 58, 82
        # Shadow layers
        for i in range(5, 0, -1):
            r = pygame.Rect(bx - i*2, by + i*2, dw, dh)
            pygame.draw.rect(self.screen, CARD_BACK, r, border_radius=5)
            pygame.draw.rect(self.screen, WHITE,     r, 1, border_radius=5)
        # Top card with oval
        top = pygame.Rect(bx, by, dw, dh)
        pygame.draw.rect(self.screen, CARD_BACK, top, border_radius=5)
        pygame.draw.rect(self.screen, WHITE,     top, 2, border_radius=5)
        pygame.draw.ellipse(self.screen, WHITE, top.inflate(-14, -20), 2)
        # Card count
        cnt = self.f_small.render(f"{self.game.deck.count} cards", True, GRAY)
        self.screen.blit(cnt, cnt.get_rect(center=(bx + dw//2, by + dh + 14)))

    # ── Card ──────────────────────────────────────────────────────────────────

    def _draw_card(self, x: int, y: int, card):
        rect = pygame.Rect(x, y, CARD_W, CARD_H)
        shadow = rect.move(3, 3)
        pygame.draw.rect(self.screen, (10, 50, 10), shadow, border_radius=7)

        if not card.face_up:
            pygame.draw.rect(self.screen, CARD_BACK, rect, border_radius=7)
            pygame.draw.rect(self.screen, WHITE,      rect, 2, border_radius=7)
            pygame.draw.ellipse(self.screen, WHITE, rect.inflate(-14, -20), 2)
            return

        pygame.draw.rect(self.screen, WHITE, rect, border_radius=7)
        pygame.draw.rect(self.screen, BLACK, rect, 2, border_radius=7)

        ink = RED if card.is_red else BLACK

        rank_s = self.f_card.render(card.rank,    True, ink)
        suit_s = self.f_small.render(card.symbol, True, ink)
        self.screen.blit(rank_s, (x + 5,  y + 4))
        self.screen.blit(suit_s, (x + 5,  y + 23))

        big = self.f_suit.render(card.symbol, True, ink)
        self.screen.blit(big, big.get_rect(center=(x + CARD_W//2, y + CARD_H//2)))

        self.screen.blit(rank_s, rank_s.get_rect(bottomright=(x+CARD_W-5, y+CARD_H-22)))
        self.screen.blit(suit_s, suit_s.get_rect(bottomright=(x+CARD_W-5, y+CARD_H-5)))

    def _hand_w(self, n: int) -> int:
        return CARD_W + max(0, n - 1) * OVERLAP

    # ── Dealer ────────────────────────────────────────────────────────────────

    def _draw_dealer_area(self):
        g = self.game
        if not g.dealer.cards:
            return

        hw = self._hand_w(len(g.dealer.cards))
        x0 = max(80, (WIN_W - hw) // 2)

        lbl = self.f_small.render("D E A L E R", True, (185, 185, 185))
        self.screen.blit(lbl, lbl.get_rect(centerx=x0 + hw//2, y=DEALER_Y - 22))

        for i, card in enumerate(g.dealer.cards):
            self._draw_card(x0 + i * OVERLAP, DEALER_Y, card)

        full = g.state in (State.DEALER_TURN, State.ROUND_OVER, State.GAME_OVER)
        sv   = g.dealer.score if full else g.dealer.visible_score
        ss   = str(sv) if full else f"{sv} + ?"
        sc   = RED if g.dealer.is_bust else GOLD
        score_s = self.f_body.render(ss, True, sc)
        self.screen.blit(score_s, score_s.get_rect(centerx=x0 + hw//2,
                                                     y=DEALER_Y + CARD_H + 6))

    # ── Player ────────────────────────────────────────────────────────────────

    def _draw_player_area(self):
        g = self.game
        if not g.player.hands[0].cards:
            return

        hand_ws = [self._hand_w(len(h.cards)) for h in g.player.hands]
        total_w = sum(hand_ws) + (len(g.player.hands) - 1) * 28
        x0      = max(80, (WIN_W - total_w) // 2)

        lbl = self.f_small.render("Y O U", True, (185, 185, 185))
        self.screen.blit(lbl, lbl.get_rect(centerx=x0 + total_w//2, y=PLAYER_Y - 22))

        cursor = x0
        for i, hand in enumerate(g.player.hands):
            hw = hand_ws[i]

            # Gold glow around active hand
            if g.state == State.PLAYER_TURN and i == g.player.active_index:
                glow = pygame.Rect(cursor - 8, PLAYER_Y - 8, hw + 16, CARD_H + 16)
                pygame.draw.rect(self.screen, GOLD, glow, 3, border_radius=10)

            for j, card in enumerate(hand.cards):
                self._draw_card(cursor + j * OVERLAP, PLAYER_Y, card)

            # Score
            sc = RED if hand.is_bust else WHITE
            score_s = self.f_body.render(str(hand.score), True, sc)
            self.screen.blit(score_s, score_s.get_rect(
                centerx=cursor + hw//2, y=PLAYER_Y + CARD_H + 6))

            # Bet chip visual under each hand
            self._draw_bet_chip(cursor + hw//2, PLAYER_Y + CARD_H + 32,
                                 g.player.bets[i])

            # Result
            if i < len(g.results):
                out   = g.results[i]
                r_col = (GOLD  if out in (Outcome.WIN, Outcome.BLACKJACK)
                         else GRAY if out == Outcome.PUSH else RED)
                rs = self.f_title.render(out.value, True, r_col)
                self.screen.blit(rs, rs.get_rect(
                    centerx=cursor + hw//2, y=PLAYER_Y + CARD_H + 52))

            cursor += hw + 28

    def _draw_bet_chip(self, cx: int, cy: int, amount: int):
        """Draw a small chip showing the bet amount."""
        if amount == 0:
            return
        r = 18
        col = (130, 90, 10)
        pygame.draw.circle(self.screen, col,   (cx, cy), r)
        pygame.draw.circle(self.screen, GOLD,  (cx, cy), r,     2)
        pygame.draw.circle(self.screen, GOLD,  (cx, cy), r - 5, 1)
        t = self.f_chip.render(f"${amount}", True, WHITE)
        self.screen.blit(t, t.get_rect(center=(cx, cy)))

    # ── Bottom bar ────────────────────────────────────────────────────────────

    def _draw_bar(self):
        """Dark felt-edged bar housing the betting chips and action buttons."""
        bar = pygame.Rect(0, BAR_Y, WIN_W, WIN_H - BAR_Y)
        pygame.draw.rect(self.screen, (15, 10, 4), bar)
        pygame.draw.line(self.screen, GOLD, (0, BAR_Y), (WIN_W, BAR_Y), 2)

        g, s = self.game, self.game.state

        if s == State.BETTING:
            for c in self.chips:
                c.enabled = g.player.chips >= c.value
                c.draw(self.screen, self.f_chip)
            # Pending bet display
            if g.player.bets[0] > 0:
                bt = self.f_hud.render(f"Bet: ${g.player.bets[0]}", True, GOLD)
                self.screen.blit(bt, (68, BAR_Y + 8))
            self.btn_clr.enabled  = g.player.bets[0] > 0
            self.btn_deal.enabled = g.player.bets[0] > 0
            self.btn_clr.draw(self.screen, self.f_body)
            self.btn_deal.draw(self.screen, self.f_body)

        elif s == State.INSURANCE:
            self.btn_ins_y.enabled = g.can_insure
            self.btn_ins_y.draw(self.screen, self.f_body)
            self.btn_ins_n.draw(self.screen, self.f_body)

        elif s == State.PLAYER_TURN:
            self.btn_double.enabled = g.can_double
            self.btn_split.enabled  = g.can_split
            for b in (self.btn_hit, self.btn_stand, self.btn_double, self.btn_split):
                b.draw(self.screen, self.f_body)

        elif s == State.ROUND_OVER:
            self.btn_next.draw(self.screen, self.f_body)

        elif s == State.GAME_OVER:
            self.btn_restart.draw(self.screen, self.f_body)

    # ── Balance badge ─────────────────────────────────────────────────────────

    def _draw_balance(self):
        g   = self.game
        txt = self.f_hud.render(f"BALANCE  {g.player.chips}", True, GOLD)
        pad = 10
        bg  = pygame.Rect(8, 8, txt.get_width() + pad*2, txt.get_height() + pad)
        pygame.draw.rect(self.screen, (0, 0, 0), bg, border_radius=6)
        pygame.draw.rect(self.screen, GOLD,      bg, 1, border_radius=6)
        self.screen.blit(txt, (bg.x + pad, bg.y + pad//2))

    # ── Message ───────────────────────────────────────────────────────────────

    def _draw_message(self):
        msg = self.game.message
        if not msg:
            return
        txt = self.f_body.render(msg, True, WHITE)
        w   = txt.get_width() + 28
        h   = txt.get_height() + 10
        bg  = pygame.Rect((WIN_W - w)//2, BAR_Y - h - 8, w, h)
        pygame.draw.rect(self.screen, (0, 0, 0), bg, border_radius=8)
        pygame.draw.rect(self.screen, (80, 80, 80), bg, 1, border_radius=8)
        self.screen.blit(txt, txt.get_rect(center=bg.center))
