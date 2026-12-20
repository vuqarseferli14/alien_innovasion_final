"""Hangar: buy ships, helper rockets and upgrades with coins."""
from __future__ import annotations

from collections.abc import Callable

import pygame

from .. import constants as C
from .. import shop
from ..data import (
    AMMO,
    HELPER_ORDER,
    HELPERS,
    SHIP_ORDER,
    SHIPS,
    UPGRADE_ORDER,
    UPGRADES,
    helper_cooldown,
    helper_damage,
)
from ..graphics import helper_sprite, ship_sprite
from ..ui import Button, draw_text, panel
from .base import MenuLikeScene

TABS = ["SHIPS", "HELPERS", "UPGRADES"]
ROW_X, ROW_W, ROW_H, ROW_GAP, ROW_Y0 = 40, 880, 88, 8, 160


class HangarScene(MenuLikeScene):
    def __init__(self, app, tab: int = 0) -> None:
        super().__init__(app, seed=2)
        self.save = app.save
        self.tab = tab
        self.sel = 0
        self.msg = ""
        self.msg_ok = True
        self.msg_t = 0.0
        self.rows: list[dict] = []
        self.back = Button((40, 664, 180, 44), "BACK", self.go_back, size=30)
        self.tab_rects = [pygame.Rect(40 + i * 190, 98, 180, 42) for i in range(len(TABS))]
        self._rebuild()

    def on_enter(self) -> None:
        self.app.audio.play_music("menu")

    # ------------------------------------------------------------ data
    def _do(self, fn: Callable, key: str) -> None:
        ok, msg = fn(self.save, key)
        self.msg, self.msg_ok, self.msg_t = msg, ok, 2.6
        self.app.audio.sfx("buy" if ok else "error")
        if ok:
            self.save.save()
            self._rebuild()

    def _rows(self) -> list[dict]:
        rows: list[dict] = []
        sd = self.save
        if self.tab == 0:
            for key in SHIP_ORDER:
                s = SHIPS[key]
                owned = sd.owns_ship(key)
                equipped = sd.data["selected_ship"] == key
                if equipped:
                    action = ("EQUIPPED", False, lambda: None)
                elif owned:
                    action = ("EQUIP", True, lambda k=key: self._do(shop.select_ship, k))
                else:
                    action = (f"BUY  {s.cost}", sd.coins >= s.cost, lambda k=key: self._do(shop.buy_ship, k))
                rows.append(dict(
                    title=s.name, desc=s.description,
                    stats=f"HP {s.max_hp}  SPD {int(s.speed)}  SLOTS {s.helper_slots}  {AMMO[s.ammo].name}",
                    icon=lambda k=key: ship_sprite(k, 64), highlight=equipped, actions=[action]))
        elif self.tab == 1:
            for key in HELPER_ORDER:
                h = HELPERS[key]
                n, lvl = sd.helper_count(key), sd.helper_level(key)
                if key == "shield":
                    stats = f"RECHARGE {helper_cooldown(h, lvl):.1f}s"
                else:
                    stats = f"DMG {helper_damage(h, lvl):.1f}   FIRE {1 / helper_cooldown(h, lvl):.1f}/s"
                buy_cost = shop.next_helper_unit_cost(sd, key)
                up_cost = shop.next_helper_upgrade_cost(sd, key)
                buy = ("MAX OWNED", False, lambda: None) if buy_cost is None else (
                    f"BUY +1  {buy_cost}", sd.coins >= buy_cost, lambda k=key: self._do(shop.buy_helper, k))
                up = ("MAX LEVEL", False, lambda: None) if up_cost is None else (
                    f"UPGRADE  {up_cost}", n > 0 and sd.coins >= up_cost,
                    lambda k=key: self._do(shop.upgrade_helper, k))
                rows.append(dict(
                    title=f"{h.name}   x{n}   Lv {lvl}", desc=h.description, stats=stats,
                    icon=lambda k=key: helper_sprite(k, 44), highlight=n > 0, actions=[buy, up]))
        else:
            for key in UPGRADE_ORDER:
                u = UPGRADES[key]
                lvl = sd.upgrade_level(key)
                cost = shop.next_upgrade_cost(sd, key)
                action = ("MAX LEVEL", False, lambda: None) if cost is None else (
                    f"UPGRADE  {cost}", sd.coins >= cost, lambda k=key: self._do(shop.buy_upgrade, k))
                rows.append(dict(
                    title=u.name, desc=u.description, stats=None, pips=(lvl, u.max_level),
                    icon=None, glyph=u.name[0], highlight=lvl > 0, actions=[action]))
        return rows

    def _rebuild(self) -> None:
        self.rows = self._rows()
        self.sel = min(self.sel, len(self.rows) - 1)
        self.row_buttons: list[list[Button]] = []
        for i, row in enumerate(self.rows):
            y = ROW_Y0 + i * (ROW_H + ROW_GAP)
            n = len(row["actions"])
            btns = []
            for j, (label, enabled, fn) in enumerate(row["actions"]):
                x = ROW_X + ROW_W - 190 * (n - j) - 10 + 10
                btns.append(Button((x, y + 21, 180, 46), label, fn, size=26, enabled=enabled))
            self.row_buttons.append(btns)

    # ------------------------------------------------------------ events
    def go_back(self) -> None:
        self.app.audio.sfx("back")
        self.save.save()
        from .menu import MenuScene
        self.app.change_scene(MenuScene(self.app))

    def set_tab(self, i: int) -> None:
        if i != self.tab:
            self.tab = i % len(TABS)
            self.sel = 0
            self.app.audio.sfx("hover")
            self._rebuild()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            k = event.key
            if k == pygame.K_ESCAPE:
                self.go_back()
            elif k == pygame.K_LEFT:
                self.set_tab((self.tab - 1) % len(TABS))
            elif k in (pygame.K_RIGHT, pygame.K_TAB):
                self.set_tab((self.tab + 1) % len(TABS))
            elif k in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(self.rows)
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.rows)
            elif k in (pygame.K_RETURN, pygame.K_SPACE):
                self._press(self.sel, 0)
            elif k == pygame.K_u:
                self._press(self.sel, 1)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self.tab_rects):
                if r.collidepoint(event.pos):
                    self.set_tab(i)
                    return
            if self.back.handle_event(event):
                return
            for i, btns in enumerate(self.row_buttons):
                for j, b in enumerate(btns):
                    if b.rect.collidepoint(event.pos):
                        self.sel = i
                        if b.enabled:
                            self._press(i, j)
                        else:
                            self.app.audio.sfx("error")
                            self.msg, self.msg_ok, self.msg_t = self._why_disabled(i, j), False, 2.0
                        return
            for i in range(len(self.rows)):
                if pygame.Rect(ROW_X, ROW_Y0 + i * (ROW_H + ROW_GAP), ROW_W, ROW_H).collidepoint(event.pos):
                    self.sel = i

    def _why_disabled(self, i: int, j: int) -> str:
        label = self.rows[i]["actions"][j][0]
        if label in ("EQUIPPED",):
            return "Already equipped."
        if label.startswith("MAX"):
            return "Already at the maximum."
        if label.startswith("UPGRADE") and self.tab == 1 and self.save.helper_count(HELPER_ORDER[i]) == 0:
            return "Buy one first."
        return shop.NOT_ENOUGH

    def _press(self, i: int, j: int) -> None:
        if j >= len(self.row_buttons[i]):
            return
        b = self.row_buttons[i][j]
        if b.enabled:
            b.click()
        else:
            self.app.audio.sfx("error")
            self.msg, self.msg_ok, self.msg_t = self._why_disabled(i, j), False, 2.0

    # ------------------------------------------------------------ update/draw
    def update(self, dt: float) -> None:
        super().update(dt)
        self.msg_t = max(0.0, self.msg_t - dt)
        mouse = pygame.mouse.get_pos()
        self.back.update(dt, mouse)
        for btns in self.row_buttons:
            for b in btns:
                b.update(dt, mouse)

    def draw(self, surf: pygame.Surface) -> None:
        self.draw_backdrop(surf)
        draw_text(surf, "HANGAR", 62, C.CYAN, (40, 52), "midleft")
        self.draw_coins(surf)

        for i, r in enumerate(self.tab_rects):
            active = i == self.tab
            panel(surf, r, (16, 44, 120) if active else (7, 13, 34), C.CYAN if active else (30, 70, 160), 2, 8)
            draw_text(surf, TABS[i], 28, C.WHITE if active else (130, 160, 220), r.center, shadow=None)

        if self.tab == 1:
            ship = SHIPS[self.save.data["selected_ship"]]
            used = len(shop.loadout(self.save))
            draw_text(surf, f"Slots on {ship.name}: {used}/{ship.helper_slots}", 24, C.ICE,
                      (C.WIDTH - 40, 118), "midright", shadow=None)

        for i, row in enumerate(self.rows):
            self._draw_row(surf, i, row)
        self.back.draw(surf)

        if self.msg_t > 0:
            alpha = int(255 * min(1.0, self.msg_t / 0.5))
            draw_text(surf, self.msg, 30, C.GREEN if self.msg_ok else C.RED, (C.WIDTH - 40, 686), "midright", alpha=alpha)
        else:
            hint = "<- -> tabs   Up/Down select   Enter buy   U upgrade (helpers)   Esc back"
            draw_text(surf, hint, 21, (75, 100, 160), (C.WIDTH - 40, 686), "midright", shadow=None)

    def _draw_row(self, surf: pygame.Surface, i: int, row: dict) -> None:
        y = ROW_Y0 + i * (ROW_H + ROW_GAP)
        rect = pygame.Rect(ROW_X, y, ROW_W, ROW_H)
        sel = i == self.sel
        border = C.CYAN if sel else ((50, 120, 255) if row["highlight"] else (28, 60, 140))
        panel(surf, rect, (10, 22, 56) if sel else (7, 14, 38), border, 3 if sel else 2, 12)

        icon_c = (rect.x + 62, rect.centery)
        if row["icon"] is not None:
            img = row["icon"]()
            surf.blit(img, img.get_rect(center=icon_c))
        else:
            pygame.draw.circle(surf, (14, 36, 100), icon_c, 28)
            pygame.draw.circle(surf, C.BLUE, icon_c, 28, 3)
            draw_text(surf, row["glyph"], 40, C.ICE, icon_c, shadow=None)

        draw_text(surf, row["title"], 32, C.WHITE, (rect.x + 120, y + 8), "topleft")
        draw_text(surf, row["desc"], 21, (140, 170, 225), (rect.x + 120, y + 38), "topleft", shadow=None)
        if row.get("pips"):
            lvl, mx = row["pips"]
            for k in range(mx):
                r = pygame.Rect(rect.x + 120 + k * 26, y + 62, 20, 14)
                pygame.draw.rect(surf, C.CYAN if k < lvl else (20, 34, 74), r, border_radius=3)
                pygame.draw.rect(surf, (40, 100, 220), r, 1, border_radius=3)
        elif row["stats"]:
            draw_text(surf, row["stats"], 21, C.CYAN, (rect.x + 120, y + 62), "topleft", shadow=None)

        for b in self.row_buttons[i]:
            b.draw(surf)
