import gc
import tkinter as tk
from time import monotonic, sleep
import unittest
from unittest.mock import MagicMock, patch

from axelrod_simulator import ui


class StartupTests(unittest.TestCase):
    def test_default_settings_survive_widget_creation(self):
        # Real Tcl variables reproduce the lifetime issue without a display.
        interpreter = tk.Tcl()
        string_var, double_var, bool_var = tk.StringVar, tk.DoubleVar, tk.BooleanVar
        with patch.multiple(ui.ttk, **{
            name: MagicMock() for name in (
                "Style", "Frame", "Label", "LabelFrame", "Entry", "Button",
                "Combobox", "Checkbutton", "Scale",
            )
        }), patch.object(ui.tk, "Canvas", MagicMock()), patch.object(
            ui.tk, "StringVar", side_effect=lambda **kw: string_var(interpreter, **kw)
        ), patch.object(
            ui.tk, "DoubleVar", side_effect=lambda **kw: double_var(interpreter, **kw)
        ), patch.object(
            ui.tk, "BooleanVar", side_effect=lambda **kw: bool_var(interpreter, **kw)
        ), patch.object(ui.messagebox, "showerror") as error:
            root = MagicMock()
            app = ui.SimulatorApp(root)
            gc.collect()
            self.assertEqual([var.get() for var in app.inputs.values()],
                             ["14", "20", "150", "1", "42", "100", "1"])
            app.reset()
            error.assert_not_called()
            _, _, tournament, grid = root.after.call_args.args
            self.assertEqual(tournament.config.challenger, "Tit for Tat")
            self.assertEqual(grid.count("Tit for Tat"), 9)

    def test_playback_runs_generations_and_pause_cancels_timer(self):
        from axelrod_simulator.config import Config
        from axelrod_simulator.territory import Territory
        from axelrod_simulator.tournament import Tournament

        root = tk.Tcl()
        errors = []
        root.report_callback_exception = lambda *args: errors.append(args)
        config = Config(challenger="Tit for Tat", layout="Single block")
        tournament = Tournament(config)
        list(tournament.rounds())
        app = ui.SimulatorApp.__new__(ui.SimulatorApp)
        app.root = root
        app.territory = Territory(config, tournament.payoff_table())
        app.initializing = False
        app.playing = False
        app.tick_id = None
        app.delay = tk.DoubleVar(root, value=3.5)
        app.series = [app.territory.counts()]
        app.shares = {}
        app.status = tk.StringVar(root)
        app.details = tk.StringVar(root)
        app.selected_cell = None
        app.chart = MagicMock()
        app.chart.winfo_width.return_value = 600
        app.map = MagicMock()
        app.map.winfo_width.return_value = 600
        app.map.winfo_height.return_value = 420
        app.update_controls = MagicMock()

        app.start()
        deadline = monotonic() + 2
        while app.territory.number < 3 and monotonic() < deadline:
            root.update()
            sleep(0.001)
        self.assertEqual(errors, [])
        self.assertGreaterEqual(app.territory.number, 3)
        self.assertEqual(len(app.series), app.territory.number + 1)
        self.assertTrue(any(call.kwargs.get("outline") == "#ffffff"
                            for call in app.map.create_rectangle.call_args_list))
        app.chart.create_line.assert_called()
        app.pause()
        number = app.territory.number
        sleep(0.01)
        root.update()
        self.assertEqual(app.territory.number, number)
        self.assertIsNone(app.tick_id)
