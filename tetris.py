#!/usr/bin/env python3
"""Terminal Tetris - a classic Tetris clone for the command line."""

import curses
import random
import time

BOARD_W = 10
BOARD_H = 20

# Each shape is defined as a set of (row, col) cells inside an NxN box.
SHAPES = {
    "I": (4, [(1, 0), (1, 1), (1, 2), (1, 3)]),
    "O": (2, [(0, 0), (0, 1), (1, 0), (1, 1)]),
    "T": (3, [(0, 1), (1, 0), (1, 1), (1, 2)]),
    "S": (3, [(0, 1), (0, 2), (1, 0), (1, 1)]),
    "Z": (3, [(0, 0), (0, 1), (1, 1), (1, 2)]),
    "J": (3, [(0, 0), (1, 0), (1, 1), (1, 2)]),
    "L": (3, [(0, 2), (1, 0), (1, 1), (1, 2)]),
}

COLOR_ORDER = ["I", "O", "T", "S", "Z", "J", "L"]


def rotate_cells(cells, size):
    """Rotate a set of (row, col) cells 90 degrees clockwise inside an NxN box."""
    return [(c, size - 1 - r) for (r, c) in cells]


def build_rotations():
    rotations = {}
    for name, (size, cells) in SHAPES.items():
        states = []
        current = cells
        seen = set()
        for _ in range(4):
            key = tuple(sorted(current))
            if key in seen:
                # shape has fewer than 4 distinct rotations (e.g. O)
                states.append(states[-1])
                continue
            seen.add(key)
            states.append(current)
            current = rotate_cells(current, size)
        rotations[name] = (size, states)
    return rotations


ROTATIONS = build_rotations()

WALL_KICKS = [0, -1, 1, -2, 2]

SCORE_TABLE = {1: 100, 2: 300, 3: 500, 4: 800}


class Bag:
    """7-bag randomizer: each piece appears once before the bag reshuffles."""

    def __init__(self):
        self._bag = []

    def next(self):
        if not self._bag:
            self._bag = list(COLOR_ORDER)
            random.shuffle(self._bag)
        return self._bag.pop()


class Piece:
    def __init__(self, name):
        self.name = name
        self.rot = 0
        self.size, self.states = ROTATIONS[name]
        self.row = 0
        self.col = (BOARD_W - self.size) // 2

    def cells(self, rot=None):
        rot = self.rot if rot is None else rot
        return self.states[rot % 4]


class Game:
    def __init__(self):
        self.board = [[0] * BOARD_W for _ in range(BOARD_H)]
        self.bag = Bag()
        self.current = Piece(self.bag.next())
        self.next_name = self.bag.next()
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.last_drop = time.time()

    def drop_interval(self):
        return max(0.08, 0.7 - (self.level - 1) * 0.05)

    def fits(self, piece, row, col, rot=None):
        for dr, dc in piece.cells(rot):
            r, c = row + dr, col + dc
            if c < 0 or c >= BOARD_W or r >= BOARD_H:
                return False
            if r >= 0 and self.board[r][c]:
                return False
        return True

    def spawn_next(self):
        self.current = Piece(self.next_name)
        self.next_name = self.bag.next()
        if not self.fits(self.current, self.current.row, self.current.col):
            self.game_over = True

    def lock_piece(self):
        color = COLOR_ORDER.index(self.current.name) + 1
        for dr, dc in self.current.cells():
            r, c = self.current.row + dr, self.current.col + dc
            if r < 0:
                self.game_over = True
                continue
            self.board[r][c] = color
        self.clear_lines()
        if not self.game_over:
            self.spawn_next()

    def clear_lines(self):
        full_rows = [r for r in range(BOARD_H) if all(self.board[r])]
        if not full_rows:
            return
        for r in full_rows:
            del self.board[r]
            self.board.insert(0, [0] * BOARD_W)
        n = len(full_rows)
        self.score += SCORE_TABLE.get(n, 0) * self.level
        self.lines += n
        self.level = self.lines // 10 + 1

    def move(self, dr, dc):
        p = self.current
        if self.fits(p, p.row + dr, p.col + dc):
            p.row += dr
            p.col += dc
            return True
        return False

    def rotate(self):
        p = self.current
        new_rot = (p.rot + 1) % 4
        for kick in WALL_KICKS:
            if self.fits(p, p.row, p.col + kick, new_rot):
                p.rot = new_rot
                p.col += kick
                return

    def hard_drop(self):
        p = self.current
        while self.fits(p, p.row + 1, p.col):
            p.row += 1
        self.lock_piece()
        self.last_drop = time.time()

    def gravity_tick(self):
        if not self.move(1, 0):
            self.lock_piece()
        self.last_drop = time.time()

    def ghost_row(self):
        p = self.current
        row = p.row
        while self.fits(p, row + 1, p.col):
            row += 1
        return row

    def update(self):
        if self.game_over or self.paused:
            return
        if time.time() - self.last_drop >= self.drop_interval():
            self.gravity_tick()


def init_colors():
    curses.start_color()
    curses.use_default_colors()
    palette = [
        curses.COLOR_CYAN,
        curses.COLOR_YELLOW,
        curses.COLOR_MAGENTA,
        curses.COLOR_GREEN,
        curses.COLOR_RED,
        curses.COLOR_BLUE,
        curses.COLOR_WHITE,
    ]
    for i, color in enumerate(palette, start=1):
        curses.init_pair(i, curses.COLOR_BLACK, color)
    curses.init_pair(20, curses.COLOR_WHITE, -1)


def draw_board(win, game, top, left):
    for r in range(BOARD_H):
        win.addstr(top + r, left, "|")
        win.addstr(top + r, left + 1 + BOARD_W * 2, "|")
    win.addstr(top + BOARD_H, left, "+" + "-" * (BOARD_W * 2) + "+")

    ghost = game.ghost_row()
    grid = [row[:] for row in game.board]
    for dr, dc in game.current.cells():
        r, c = ghost + dr, game.current.col + dc
        if 0 <= r < BOARD_H and grid[r][c] == 0:
            grid[r][c] = -1
    color = COLOR_ORDER.index(game.current.name) + 1
    for dr, dc in game.current.cells():
        r, c = game.current.row + dr, game.current.col + dc
        if 0 <= r < BOARD_H:
            grid[r][c] = color

    for r in range(BOARD_H):
        for c in range(BOARD_W):
            cell = grid[r][c]
            x = left + 1 + c * 2
            y = top + r
            if cell > 0:
                win.addstr(y, x, "[]", curses.color_pair(cell) | curses.A_BOLD)
            elif cell == -1:
                win.addstr(y, x, "::", curses.color_pair(20))
            else:
                win.addstr(y, x, " .", curses.color_pair(20))


def draw_preview(win, name, top, left):
    win.addstr(top, left, "Next:")
    size, states = ROTATIONS[name]
    cells = states[0]
    color = COLOR_ORDER.index(name) + 1
    for r in range(4):
        for c in range(4):
            x = left + c * 2
            y = top + 1 + r
            if (r, c) in cells:
                win.addstr(y, x, "[]", curses.color_pair(color) | curses.A_BOLD)
            else:
                win.addstr(y, x, "  ")


def draw_sidebar(win, game, top, left):
    lines = [
        f"Score: {game.score}",
        f"Lines: {game.lines}",
        f"Level: {game.level}",
        "",
        "Controls:",
        " Left/Right - move",
        " Up - rotate",
        " Down - soft drop",
        " Space - hard drop",
        " P - pause",
        " Q - quit",
    ]
    for i, line in enumerate(lines):
        win.addstr(top + i, left, line)


def run(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(30)
    init_colors()

    while True:
        game = Game()
        result = play(stdscr, game)
        if result == "quit":
            break


def play(stdscr, game):
    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()
        if h < BOARD_H + 3 or w < BOARD_W * 2 + 20:
            stdscr.addstr(0, 0, "Terminal too small, please resize.")
            stdscr.refresh()
            time.sleep(0.2)
            key = stdscr.getch()
            if key in (ord("q"), ord("Q")):
                return "quit"
            continue

        top, left = 1, 2
        draw_board(stdscr, game, top, left)
        draw_preview(stdscr, game.next_name, top, left + BOARD_W * 2 + 4)
        draw_sidebar(stdscr, game, top + 6, left + BOARD_W * 2 + 4)

        if game.paused:
            stdscr.addstr(top + BOARD_H // 2, left + BOARD_W - 3, "PAUSED")
        if game.game_over:
            msg = f"GAME OVER  Score: {game.score}  (press R to restart, Q to quit)"
            stdscr.addstr(top + BOARD_H + 2, left, msg[: max(0, w - left - 1)])

        stdscr.refresh()

        key = stdscr.getch()
        if key != -1:
            ch = chr(key) if 0 <= key < 256 else ""
            if ch in ("q", "Q"):
                return "quit"
            if game.game_over:
                if ch in ("r", "R"):
                    return "restart"
                continue
            if ch in ("p", "P"):
                game.paused = not game.paused
            elif not game.paused:
                if key == curses.KEY_LEFT:
                    game.move(0, -1)
                elif key == curses.KEY_RIGHT:
                    game.move(0, 1)
                elif key == curses.KEY_UP:
                    game.rotate()
                elif key == curses.KEY_DOWN:
                    if not game.move(1, 0):
                        game.lock_piece()
                    game.last_drop = time.time()
                elif ch == " ":
                    game.hard_drop()

        game.update()


def main():
    try:
        curses.wrapper(run)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
