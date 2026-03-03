import random
import time
import tkinter as tk
from tkinter import messagebox


class MinesweeperApp:
    NUMBER_COLORS = {
        1: "blue",
        2: "green",
        3: "red",
        4: "navy",
        5: "maroon",
        6: "teal",
        7: "black",
        8: "gray",
    }
    MIN_DIMENSION = 5
    MAX_DIMENSION = 30

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Minesweeper - DFS")

        self.rows_var = tk.StringVar(value="9")
        self.cols_var = tk.StringVar(value="9")
        self.mines_var = tk.StringVar(value="10")
        self.status_var = tk.StringVar(value="Status: Ready")
        self.timer_var = tk.StringVar(value="Time: 0s")
        self.counter_var = tk.StringVar(value="Mines: 10 | Flags: 0")

        self.timer_job = None
        self.start_time = None

        self.rows = 9
        self.cols = 9
        self.mine_count = 10
        self.total_safe_cells = self.rows * self.cols - self.mine_count

        self.buttons = []
        self.mine_grid = []
        self.revealed = []
        self.flagged = []
        self.adjacent = []

        self.first_click = True
        self.game_over = False
        self.flags_used = 0
        self.revealed_safe_count = 0

        self._build_ui()
        self.new_game()

    def _build_ui(self) -> None:
        top = tk.Frame(self.root, padx=8, pady=8)
        top.pack(fill=tk.X)

        tk.Label(top, text="Rows:").grid(row=0, column=0, sticky="w")
        tk.Entry(top, width=5, textvariable=self.rows_var).grid(row=0, column=1, padx=(0, 10))

        tk.Label(top, text="Cols:").grid(row=0, column=2, sticky="w")
        tk.Entry(top, width=5, textvariable=self.cols_var).grid(row=0, column=3, padx=(0, 10))

        tk.Label(top, text="Mines:").grid(row=0, column=4, sticky="w")
        tk.Entry(top, width=6, textvariable=self.mines_var).grid(row=0, column=5, padx=(0, 10))

        tk.Button(top, text="New Game", command=self.new_game).grid(row=0, column=6, padx=(0, 12))
        tk.Label(top, textvariable=self.counter_var, font=("Consolas", 10, "bold")).grid(row=0, column=7, padx=(0, 12))
        tk.Label(top, textvariable=self.timer_var, font=("Consolas", 10, "bold")).grid(row=0, column=8)

        self.status_label = tk.Label(self.root, textvariable=self.status_var, anchor="w", padx=8)
        self.status_label.pack(fill=tk.X)

        self.board_frame = tk.Frame(self.root, padx=8, pady=8)
        self.board_frame.pack(fill=tk.BOTH, expand=True)

    def _parse_settings(self):
        try:
            rows = int(self.rows_var.get())
            cols = int(self.cols_var.get())
            mines = int(self.mines_var.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Rows, Cols, and Mines must be integers.")
            return None

        if not (self.MIN_DIMENSION <= rows <= self.MAX_DIMENSION):
            messagebox.showerror(
                "Invalid rows",
                f"Rows must be between {self.MIN_DIMENSION} and {self.MAX_DIMENSION}.",
            )
            return None

        if not (self.MIN_DIMENSION <= cols <= self.MAX_DIMENSION):
            messagebox.showerror(
                "Invalid cols",
                f"Cols must be between {self.MIN_DIMENSION} and {self.MAX_DIMENSION}.",
            )
            return None

        max_mines = rows * cols - 1
        if mines < 1 or mines > max_mines:
            messagebox.showerror(
                "Invalid mines",
                f"Mines must be in range [1, {max_mines}].",
            )
            return None

        return rows, cols, mines

    def new_game(self) -> None:
        settings = self._parse_settings()
        if settings is None:
            return

        self.rows, self.cols, self.mine_count = settings
        self.total_safe_cells = self.rows * self.cols - self.mine_count

        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        self.start_time = None

        self.first_click = True
        self.game_over = False
        self.flags_used = 0
        self.revealed_safe_count = 0

        self.mine_grid = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        self.revealed = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        self.flagged = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        self.adjacent = [[0 for _ in range(self.cols)] for _ in range(self.rows)]

        self._build_board_buttons()
        self.timer_var.set("Time: 0s")
        self._update_counter()
        self._set_status("Status: New game started. Left click to reveal, right click to flag.", "black")

    def _build_board_buttons(self) -> None:
        for widget in self.board_frame.winfo_children():
            widget.destroy()

        self.buttons = []
        for r in range(self.rows):
            row_buttons = []
            for c in range(self.cols):
                btn = tk.Button(
                    self.board_frame,
                    width=2,
                    height=1,
                    font=("Consolas", 11, "bold"),
                    command=lambda rr=r, cc=c: self.on_left_click(rr, cc),
                )
                btn.grid(row=r, column=c, padx=1, pady=1, sticky="nsew")
                btn.bind("<Button-3>", lambda event, rr=r, cc=c: self.on_right_click(event, rr, cc))
                btn.bind("<Control-Button-1>", lambda event, rr=r, cc=c: self.on_right_click(event, rr, cc))
                row_buttons.append(btn)
            self.buttons.append(row_buttons)

        for r in range(self.rows):
            self.board_frame.grid_rowconfigure(r, weight=1)
        for c in range(self.cols):
            self.board_frame.grid_columnconfigure(c, weight=1)

    def _set_status(self, text: str, color: str) -> None:
        self.status_var.set(text)
        self.status_label.configure(fg=color)

    def _update_counter(self) -> None:
        self.counter_var.set(f"Mines: {self.mine_count} | Flags: {self.flags_used}")

    def _in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def _neighbors(self, r: int, c: int):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if self._in_bounds(nr, nc):
                    yield nr, nc

    def _place_mines(self, first_r: int, first_c: int) -> None:
        cells = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if not (r == first_r and c == first_c)
        ]
        for r, c in random.sample(cells, self.mine_count):
            self.mine_grid[r][c] = True

    def _compute_adjacent_counts(self) -> None:
        for r in range(self.rows):
            for c in range(self.cols):
                if self.mine_grid[r][c]:
                    self.adjacent[r][c] = -1
                    continue
                count = 0
                for nr, nc in self._neighbors(r, c):
                    if self.mine_grid[nr][nc]:
                        count += 1
                self.adjacent[r][c] = count

    def _start_timer(self) -> None:
        if self.start_time is None:
            self.start_time = time.time()
            self._tick_timer()

    def _tick_timer(self) -> None:
        if self.game_over:
            return
        elapsed = 0 if self.start_time is None else int(time.time() - self.start_time)
        self.timer_var.set(f"Time: {elapsed}s")
        self.timer_job = self.root.after(1000, self._tick_timer)

    def on_right_click(self, event, r: int, c: int):
        if self.game_over or self.revealed[r][c]:
            return "break"

        self.flagged[r][c] = not self.flagged[r][c]
        if self.flagged[r][c]:
            self.flags_used += 1
            self.buttons[r][c].configure(text="F", fg="darkred")
        else:
            self.flags_used -= 1
            self.buttons[r][c].configure(text="", fg="black")

        self._update_counter()
        return "break"

    def on_left_click(self, r: int, c: int) -> None:
        if self.game_over or self.revealed[r][c] or self.flagged[r][c]:
            return

        if self.first_click:
            self._place_mines(r, c)
            self._compute_adjacent_counts()
            self.first_click = False
            self._start_timer()

        if self.mine_grid[r][c]:
            self._finish_game(False, clicked_mine=(r, c))
            return

        self._reveal_with_dfs(r, c)
        if self.revealed_safe_count == self.total_safe_cells:
            self._finish_game(True)

    def _reveal_with_dfs(self, start_r: int, start_c: int) -> None:
        stack = [(start_r, start_c)]
        while stack:
            r, c = stack.pop()
            if not self._in_bounds(r, c):
                continue
            if self.revealed[r][c] or self.flagged[r][c]:
                continue
            if self.mine_grid[r][c]:
                continue

            self._reveal_cell(r, c)
            if self.adjacent[r][c] == 0:
                for nr, nc in self._neighbors(r, c):
                    if not self.revealed[nr][nc] and not self.flagged[nr][nc]:
                        stack.append((nr, nc))

    def _reveal_cell(self, r: int, c: int) -> None:
        self.revealed[r][c] = True
        self.revealed_safe_count += 1

        btn = self.buttons[r][c]
        btn.configure(relief=tk.SUNKEN, state=tk.DISABLED, bg="#d9d9d9")

        value = self.adjacent[r][c]
        if value > 0:
            btn.configure(text=str(value), disabledforeground=self.NUMBER_COLORS.get(value, "black"))
        else:
            btn.configure(text="")

    def _reveal_all_mines(self, clicked_mine=None) -> None:
        for r in range(self.rows):
            for c in range(self.cols):
                btn = self.buttons[r][c]
                if self.mine_grid[r][c]:
                    if clicked_mine == (r, c):
                        btn.configure(text="*", bg="#ff6666", disabledforeground="black")
                    else:
                        btn.configure(text="*", bg="#ffb3b3", disabledforeground="black")
                elif self.flagged[r][c]:
                    btn.configure(text="X", bg="#ffe0b3", disabledforeground="black")

    def _finish_game(self, win: bool, clicked_mine=None) -> None:
        self.game_over = True
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        if win:
            self._set_status("Status: You win! All safe cells are revealed.", "green")
            for r in range(self.rows):
                for c in range(self.cols):
                    if self.mine_grid[r][c] and not self.flagged[r][c]:
                        self.buttons[r][c].configure(text="F", fg="darkred")
        else:
            self._set_status("Status: You clicked a mine. Game over.", "red")
            self._reveal_all_mines(clicked_mine=clicked_mine)

        for r in range(self.rows):
            for c in range(self.cols):
                self.buttons[r][c].configure(state=tk.DISABLED)


def main() -> None:
    root = tk.Tk()
    MinesweeperApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
