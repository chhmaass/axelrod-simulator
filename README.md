# Axelrod Spatial Cooperation Simulator

A Python desktop app for exploring territorial strategy adoption in the
iterated Prisoner's Dilemma. Select strategies, configure a run, and follow
the grid and territory shares one generation at a time.

## Run from source

Requires Python 3.10 or later with Tkinter.

### Windows (PowerShell)

From the extracted project directory, create a project-specific virtual
environment and use its Python directly:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m axelrod_simulator
```

Run the last command to launch the app again. You can skip activation because
the commands use the virtual environment's interpreter directly.

### Linux or macOS

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -e .
./.venv/bin/python -m axelrod_simulator
```

Some Linux distributions provide Tkinter through a separate system package.

## Use the simulator

Choose strategies and settings, then select **Apply settings / restart** to
generate an equal-share random map and calculate its payoff table. Select
**Start** for automatic playback or **Next generation** for a single update.
Click a cell to inspect the scores behind the latest update.

**Invasion** is the default experiment. Choose one challenger, set its
starting cell count, and fill the remaining grid with Defect Only. The
starting share appears beside the count. Use **Equal-share tournament**
to run the original experiment with a selection of strategies.

| Layout | Starting positions |
| --- | --- |
| Random | Sample distinct cells uniformly. Adjacent cells can form clusters. |
| Isolated | Place cells with no edge-sharing challenger neighbors, including at wrapped edges. |
| Single block | Place one centered, compact group. Nine cells form a 3 × 3 block. |
| Mixed clusters | Vary the split, shapes, and positions with the seed. Include a connected group and an isolated cell, keeping all groups apart. Requires at least three challenger cells. |

The status shows the challenger’s current and starting cell counts.
White outlines show gains in the latest generation and orange outlines
show losses. At the end, the app reports extinction, survival with
losses, survival at the starting count, or expansion. At the generation
limit, it reports the outcome observed so far.

**Adoption probability** p controls how often an eligible cell changes
strategy. At p=1 all eligible changes are applied. At p=0 the map is
frozen. Intermediate values can produce a generation with no changes
even when a change remains possible. Change p or w with the same seed
and layout settings to reuse the starting positions.

The app evaluates all pairings in lockstep, including self-play. Each match
has a separate history and two independent players. Both moves in a round
use the history through the previous round. The app applies round weights
of w^(t-1) and uses the resulting payoff table throughout the run. Start-map,
match, and territorial randomness use separate reproducible streams.

Cells compare their average payoff against four wraparound neighbors and
adopt the strategy of a strictly better neighbor with the highest score.
All cells update simultaneously. The run ends when no strategy change is
possible or the generation limit is reached.

## Strategies

The table describes the rules as implemented in the simulator. `C` means
cooperate and `D` means defect. Each match starts with a fresh history.

| Strategy | Opening | What it does next | Randomness |
| --- | --- | --- | --- |
| Tit for Tat | C | Copies the opponent's previous move. | None |
| Defect Only | D | Defects every round. | None |
| Cooperate Only | C | Cooperates every round. | None |
| Random | C or D | Chooses independently each round. | 50% C and 50% D |
| Tideman & Chieruzzi | C | Punishes defections with increasingly long runs of D. It can reset its punishment state with two cooperative moves if it leads by at least 10 points, the opponent just cooperated, and the defection count passes its statistical threshold. Resets are at least 20 rounds apart. | None |
| Nydegger | C | Copies the opponent in round 2. It does the same in round 3, except that it defects against an opening of D then C. From round 4 onward it uses a fixed lookup rule based on both players' moves in the previous three rounds. | None |
| Grofman | C | Cooperates if both players made the same previous move. If their moves differed, it cooperates with probability 2/7. | 2/7 C and 5/7 D after mismatched moves |
| Shubik | C | Cooperates except when punishing. If the opponent defected while Shubik cooperated, it starts a punishment of one D the first time, two the second time, and so on. | None |
| Stein & Rapoport | C for four rounds | Copies the opponent's previous move by default. Every 15 rounds, it tests whether the opponent's move counts are compatible with a 50/50 split. If they are, it defects until the next test. | None |
| Friedman / Grudger | C | Cooperates until the opponent defects once, then defects for the rest of the match. | None |

For the exact rules, see [`strategies.py`](src/axelrod_simulator/strategies.py).

## Historical strategy choices

The catalog uses first-tournament reconstructions as specified in the
project requirements. The historical rules are adapted from
[Axelrod-Python 4.14.0](https://axelrod.readthedocs.io/en/stable/discussion/overview_of_past_tournaments.html).
The app uses a hidden ending. For Tideman & Chieruzzi this omits both the
final-two-round defection and the remaining-rounds prerequisite on a fresh
start. Stein & Rapoport uses the original timing of the reconstruction's
50/50 chi-square check and a 5% significance threshold. See
THIRD_PARTY_LICENSE.txt for the upstream license.

One fixed-length match per pairing and configurable discounting are
experiment settings for this app. Axelrod's territorial simulation used
scores from the second tournament.

## Build a portable Windows application

From PowerShell on Windows with the Python launcher installed, run
`./build-windows.ps1`. It creates the local build environment and writes
`dist/AxelrodSimulator-Windows.zip`. Extract the complete folder and launch
`AxelrodSimulator.exe`.

## Verify the simulation

After installing the project, run `python -m unittest discover -s tests -v`.
