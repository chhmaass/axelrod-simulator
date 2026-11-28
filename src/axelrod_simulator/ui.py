"""Desktop interface for configuring and observing a territorial run."""

import tkinter as tk
from itertools import islice
from tkinter import messagebox, ttk

from .config import DEFECTOR, LAYOUTS, Config
from .layouts import starting_grid
from .strategies import STRATEGIES
from .territory import Territory
from .tournament import Tournament

COLORS = dict(zip(STRATEGIES, (
    "#2863cc", "#bd3c59", "#29805b", "#777289", "#996019",
    "#7d45ad", "#187c8c", "#ab491f", "#53621d", "#384965",
)))
BACKGROUND = "#f4f6fa"
INK = "#182842"


class SimulatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.territory = None
        self.ticks = None
        self.tick_id = None
        self.playing = False
        self.series = []
        self.selected_cell = None
        self.initializing = False

        root.title("Axelrod Spatial Cooperation Simulator")
        root.geometry("1120x800")
        root.minsize(850, 690)
        root.configure(background=BACKGROUND)
        style = ttk.Style(root)
        style.configure("TFrame", background=BACKGROUND)
        style.configure("TLabelframe", background=BACKGROUND)
        style.configure("TLabelframe.Label", background=BACKGROUND, foreground=INK)
        style.configure("TLabel", background=BACKGROUND, foreground=INK)
        style.configure("TCheckbutton", background=BACKGROUND, foreground=INK)

        body = ttk.Frame(root, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Axelrod Spatial Cooperation Simulator",
                  font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(0, 12))
        workspace = ttk.Frame(body)
        workspace.pack(fill="both", expand=True)
        sidebar = ttk.Frame(workspace)
        sidebar.pack(side="left", fill="y", padx=(0, 14))
        main = ttk.Frame(workspace)
        main.pack(side="left", fill="both", expand=True)

        settings = ttk.LabelFrame(sidebar, text="Run settings", padding=10)
        settings.pack(fill="x")
        self.mode = tk.StringVar(value="Invasion")
        ttk.Label(settings, text="Experiment").grid(row=0, column=0, sticky="w")
        ttk.Combobox(settings, textvariable=self.mode, state="readonly", width=20,
                     values=("Invasion", "Equal-share tournament")).grid(
                         row=0, column=1, sticky="ew", padx=(8, 0))
        self.inputs = {}
        for row, (key, label, value) in enumerate((
            ("rows", "Rows", 14), ("columns", "Columns", 20),
            ("rounds", "Rounds per match", 150), ("discount", "Shadow of the future (w)", 1),
            ("seed", "Random seed", 42), ("limit", "Generation limit", 100),
            ("adoption", "Adoption probability (p)", 1),
        ), start=1):
            ttk.Label(settings, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar(value=str(value))
            entry = ttk.Entry(settings, width=10, textvariable=var)
            if key in ("rows", "columns"):
                var.trace_add("write", self.update_start_share)
            entry.grid(row=row, column=1, padx=(8, 0), pady=2)
            self.inputs[key] = var

        invasion = ttk.LabelFrame(sidebar, text="Invasion settings", padding=10)
        invasion.pack(fill="x", pady=(8, 0))
        self.invasion_panel = invasion
        self.challenger = tk.StringVar(value="Tit for Tat")
        self.layout = tk.StringVar(value="Mixed clusters")
        self.challenger_count = tk.StringVar(value="9")
        for row, (label, var, values) in enumerate((
            ("Challenger", self.challenger, tuple(n for n in STRATEGIES if n != DEFECTOR)),
            ("Layout", self.layout, LAYOUTS),
        )):
            ttk.Label(invasion, text=label).grid(row=row, column=0, sticky="w")
            ttk.Combobox(invasion, textvariable=var, values=values, state="readonly",
                         width=20).grid(row=row, column=1, sticky="ew", padx=(8, 0))
        ttk.Label(invasion, text="Challenger cells").grid(row=2, column=0, sticky="w")
        ttk.Entry(invasion, textvariable=self.challenger_count, width=10).grid(
            row=2, column=1, sticky="w", padx=(8, 0))
        self.start_share = tk.StringVar()
        ttk.Label(invasion, textvariable=self.start_share).grid(
            row=3, column=0, columnspan=2, sticky="w")
        self.challenger_count.trace_add("write", self.update_start_share)
        self.update_start_share()

        catalog = ttk.LabelFrame(sidebar, text="Strategies and field shares", padding=10)
        catalog.pack(fill="x", pady=10)
        self.checks = {}
        self.shares = {}
        self.strategy_rows = {}
        for index, name in enumerate(STRATEGIES):
            swatch = tk.Canvas(catalog, width=12, height=12, highlightthickness=0,
                               background=COLORS[name])
            swatch.grid(row=index, column=0, padx=(0, 5))
            var = tk.BooleanVar(value=True)
            check = ttk.Checkbutton(catalog, text=name, variable=var)
            check.grid(row=index, column=1, sticky="w")
            legend = ttk.Label(catalog, text=name)
            legend.grid(row=index, column=1, sticky="w")
            label = ttk.Label(catalog, text="", width=7, anchor="e")
            label.grid(row=index, column=2)
            self.checks[name] = var
            self.shares[name] = label
            self.strategy_rows[name] = swatch, check, legend, label
        self.catalog = catalog
        self.apply_button = ttk.Button(sidebar, text="Apply settings / restart",
                                       command=self.reset)
        self.apply_button.pack(fill="x")
        self.mode.trace_add("write", self.update_mode)
        self.challenger.trace_add("write", self.update_mode)
        self.update_mode()

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=(0, 8))
        self.start_button = ttk.Button(controls, text="Start", command=self.start)
        self.pause_button = ttk.Button(controls, text="Pause", command=self.pause)
        self.step_button = ttk.Button(controls, text="Next generation", command=self.step)
        for button in (self.start_button, self.pause_button, self.step_button):
            button.pack(side="left", padx=(0, 6))
        self.delay = tk.DoubleVar(value=350)
        ttk.Label(controls, text="Delay (ms)").pack(side="left", padx=(8, 4))
        ttk.Scale(controls, from_=50, to=1500, variable=self.delay,
                  length=90).pack(side="left")

        self.status = tk.StringVar()
        status_label = ttk.Label(main, textvariable=self.status)
        status_label.pack(fill="x", pady=(0, 7))
        status_label.bind("<Configure>", lambda event: status_label.configure(wraplength=event.width))
        self.map = tk.Canvas(main, background="#e7ecf3", highlightthickness=0)
        self.map.pack(fill="both", expand=True)
        self.map.bind("<Configure>", lambda event: self.draw_map())
        self.map.bind("<Button-1>", self.select_cell)

        ttk.Label(main, text="Territory share by generation",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 4))
        self.chart = tk.Canvas(main, height=125, background="white", highlightthickness=0)
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda event: self.draw_chart())
        self.details = tk.StringVar(value="Select a cell to inspect its neighborhood.")
        detail = ttk.Label(main, textvariable=self.details, justify="left")
        detail.pack(fill="x", pady=(8, 0))
        detail.bind("<Configure>", lambda event: detail.configure(wraplength=event.width))
        root.after_idle(self.reset)

    def update_start_share(self, *_):
        try:
            total = int(self.inputs["rows"].get()) * int(self.inputs["columns"].get())
            count = int(self.challenger_count.get())
            if not 0 < count < total / 2:
                raise ValueError
        except (ValueError, KeyError):
            self.start_share.set("Enter a valid minority cell count.")
        else:
            self.start_share.set(f"{count} of {total} cells ({count / total:.2%})")

    def update_mode(self, *_):
        invasion = self.mode.get() == "Invasion"
        if invasion:
            self.invasion_panel.pack(fill="x", pady=(8, 0), before=self.catalog)
        else:
            self.invasion_panel.pack_forget()
        # Preserve the legend of the active map until the new settings apply.
        active = self.territory.config if self.territory else None
        visible = active.strategies if active else (self.challenger.get(), DEFECTOR)
        for name, (swatch, check, legend, share) in self.strategy_rows.items():
            for widget in (swatch, check, legend, share):
                widget.grid_remove()
            if not invasion:
                swatch.grid()
                check.grid()
                share.grid()
            elif name in visible:
                swatch.grid()
                legend.grid()
                share.grid()

    def update_controls(self, reason=None):
        ready = self.territory is not None and not self.initializing and reason is None
        self.start_button.configure(state="normal" if ready and not self.playing else "disabled")
        self.step_button.configure(state="normal" if ready and not self.playing else "disabled")
        self.pause_button.configure(state="normal" if self.playing else "disabled")

    def reset(self):
        try:
            invasion = self.mode.get() == "Invasion"
            config = Config(
                strategies=tuple(name for name, var in self.checks.items() if var.get()),
                rows=int(self.inputs["rows"].get()), columns=int(self.inputs["columns"].get()),
                rounds=int(self.inputs["rounds"].get()),
                discount=float(self.inputs["discount"].get()),
                seed=int(self.inputs["seed"].get()), limit=int(self.inputs["limit"].get()),
                challenger=self.challenger.get() if invasion else None,
                challenger_count=int(self.challenger_count.get()) if invasion else 9,
                layout=self.layout.get(), adoption=float(self.inputs["adoption"].get()),
            )
            initial_grid = starting_grid(config)
        except ValueError as error:
            messagebox.showerror("Check run settings", str(error), parent=self.root)
            return

        self.pause()
        if self.tick_id is not None:
            self.root.after_cancel(self.tick_id)
        self.territory = None
        self.selected_cell = None
        self.series = []
        self.initializing = True
        tournament = Tournament(config)
        self.ticks = tournament.rounds()
        self.update_controls()
        self.draw_map()
        self.draw_chart()
        self.show_details()
        self.tick_id = self.root.after(0, self.prepare, tournament, initial_grid)

    def prepare(self, tournament, initial_grid):
        for number in islice(self.ticks, 12):
            self.status.set(f"Preparing payoffs  •  Round {number} of {tournament.config.rounds}")
        if tournament.completed_rounds < tournament.config.rounds:
            self.tick_id = self.root.after(1, self.prepare, tournament, initial_grid)
            return
        self.tick_id = None
        self.initializing = False
        self.territory = Territory(tournament.config, tournament.payoff_table(), initial_grid)
        self.update_mode()
        self.refresh(record=True)

    def start(self):
        if self.playing or self.initializing or self.territory is None:
            return
        if self.territory.end_reason() is not None:
            return
        self.playing = True
        self.refresh()
        self.schedule_generation()

    def schedule_generation(self):
        delay_ms = max(1, round(self.delay.get()))
        self.tick_id = self.root.after(delay_ms, self.advance)

    def pause(self):
        if self.playing and self.tick_id is not None:
            self.root.after_cancel(self.tick_id)
            self.tick_id = None
        self.playing = False
        if self.territory is None:
            self.update_controls()
        else:
            self.refresh()

    def step(self):
        self.advance()

    def advance(self):
        self.tick_id = None
        result = self.territory.step()
        self.refresh(record=result is not None)
        if self.playing:
            self.schedule_generation()

    def refresh(self, record=False):
        run = self.territory
        counts = run.counts()
        if record:
            self.series.append(counts)
        for name, label in self.shares.items():
            label.configure(text=f"{counts[name] / len(run.grid):.1%}"
                            if name in run.config.strategies else "")
        reason = run.end_reason()
        if reason:
            self.playing = False
        status = f"Generation {run.number} / {run.config.limit}"
        if self.playing:
            status += "   •   Playing"
        if run.last:
            status += f"   •   {run.last.changed} cells changed"
        if reason:
            status += f"   •   {reason}"
        if reason == "Stable map" and run.number == 0:
            status += " (no higher-scoring neighbor can change any cell’s strategy)"
        if run.config.challenger:
            count = counts[run.config.challenger]
            initial = run.config.challenger_count
            status += f"\n{run.config.challenger}: {count} cells ({count / len(run.grid):.2%}), started with {initial}"
            if run.last and run.last.changed:
                status += "   •   White outline: gain · orange: loss"
            if reason:
                if count == 0:
                    result = "Extinction"
                elif count < initial:
                    result = "Survival with losses"
                elif count == initial:
                    result = "Survival at starting count"
                else:
                    result = "Expansion"
                qualifier = "Outcome so far" if reason == "Generation limit reached" else "Outcome"
                status += f"\n{qualifier}: {result}"
        self.status.set(status)
        self.update_controls(reason)
        self.draw_map()
        self.draw_chart()
        self.show_details()

    def draw_map(self):
        self.map.delete("all")
        if self.territory is None:
            return
        rows, columns = self.territory.config.rows, self.territory.config.columns
        dx = self.map.winfo_width() / columns
        dy = self.map.winfo_height() / rows
        for i, name in enumerate(self.territory.grid):
            row, col = divmod(i, columns)
            self.map.create_rectangle(col * dx, row * dy, (col + 1) * dx, (row + 1) * dy,
                                      fill=COLORS[name], outline="")
            if (self.territory.config.challenger and self.territory.last
                    and self.territory.last.prior_grid[i] != name):
                gain = name == self.territory.config.challenger
                self.map.create_rectangle(col * dx + 1, row * dy + 1,
                                          (col + 1) * dx - 1, (row + 1) * dy - 1,
                                          outline="#ffffff" if gain else "#ffbd79", width=2)
        if self.selected_cell is not None:
            row, col = divmod(self.selected_cell, columns)
            for color, width in (("#182842", 5), ("white", 2)):
                self.map.create_rectangle(col * dx + 2, row * dy + 2,
                                          (col + 1) * dx - 2, (row + 1) * dy - 2,
                                          outline=color, width=width)

    def draw_chart(self):
        self.chart.delete("all")
        if not self.series:
            return
        left, top = 45, 10
        width = max(1, self.chart.winfo_width() - left - 12)
        height = 90
        for share in (0, 0.5, 1):
            y = top + height * (1 - share)
            self.chart.create_line(left, y, left + width, y, fill="#dee5ef")
            self.chart.create_text(left - 8, y, text=f"{share:.0%}", fill=INK, anchor="e")
        end = len(self.series) - 1
        self.chart.create_text(left, top + height + 12, text="0", fill=INK)
        if end:
            self.chart.create_text(left + width, top + height + 12, text=str(end), fill=INK)
        for name in self.territory.config.strategies:
            coords = []
            for generation, counts in enumerate(self.series):
                coords.extend((left + width * generation / max(end, 1),
                               top + height * (1 - counts[name] / len(self.territory.grid))))
            if end:
                self.chart.create_line(*coords, fill=COLORS[name], width=2)
            else:
                x, y = coords
                self.chart.create_oval(x - 3, y - 3, x + 3, y + 3,
                                       fill=COLORS[name], outline="")

    def select_cell(self, event):
        if self.territory is None:
            return
        config = self.territory.config
        col = int(event.x * config.columns / self.map.winfo_width())
        row = int(event.y * config.rows / self.map.winfo_height())
        if 0 <= row < config.rows and 0 <= col < config.columns:
            self.selected_cell = row * config.columns + col
            self.draw_map()
            self.show_details()

    def show_details(self):
        if self.selected_cell is None or self.territory is None:
            self.details.set("Select a cell to inspect its neighborhood.")
            return
        run, i = self.territory, self.selected_cell
        row, col = divmod(i, run.config.columns)
        last = run.last
        grid = last.prior_grid if last else run.grid
        scores = last.scores if last else run.scores()
        source = last.adopted_from[i] if last else None
        neighbors = "  •  ".join(
            f"{direction}: {grid[n]} {scores[n]:.3f}"
            for direction, n in zip(("N", "E", "S", "W"), run.neighbors[i])
        )
        if last is None:
            outcome = "Starting map"
        elif i in last.deferred:
            outcome = "Eligible to switch, but the adoption draw rejected the change"
        elif source is None:
            outcome = "Kept strategy because no neighbor scored higher"
        else:
            direction = ("north", "east", "south", "west")[run.neighbors[i].index(source)]
            if grid[i] == run.grid[i]:
                outcome = f"The {direction} neighbor scored higher and used the same strategy"
            else:
                outcome = f"Adopted {run.grid[i]} from the {direction} neighbor"
            outcome += f" ({scores[source]:.3f})"
        self.details.set(f"Cell ({row + 1}, {col + 1})  •  {grid[i]} {scores[i]:.3f}  •  "
                         f"{outcome}\n{neighbors}")


def main():
    root = tk.Tk()
    SimulatorApp(root)
    root.mainloop()
