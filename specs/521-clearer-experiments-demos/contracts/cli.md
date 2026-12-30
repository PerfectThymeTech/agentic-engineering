# Commands, cards and messages

## Start a cycle

```text
cycle start --record <record> --work <work> --user "<name>" --enable spike --enable demo
```

- `--enable` takes `spike` or `demo` and can be repeated. The result has `"switchedOn": ["spike", "demo"]`.
- Already on: nothing is stored, and `switchedOn` leaves it out.
- With `--resume`: refused. "A cycle is open. Experiments and demos can be switched on only at the start: save or
  discard this cycle, then start the next one with --enable demo."
- With `--draft-only`: nothing is written; the result has the entry `enabled` for `cycle.json`.

The gates say the same when it's off: "demos are off in this project. They can be switched on at the start of the
next cycle (`cycle start --enable demo`)."

## Answer from a request

```text
question answer --root <work> --id Q-### --choice 3 --by "<name>" --from-request --response-source human
```

Works for the variants `spike` and `demo` with choice 2, 3 or 4. Every other approval still needs its card.

## The question whether to switch it on

> **Experiments are switched off in this project. Switch them on?** Each one still needs your approval of its plan.
>
> Yes · No

## The demo card

| Choice | Before | Now |
| --- | --- | --- |
| 2 | Diagram walkthrough | unchanged |
| 3 | Simulated experience prototype | Clickable prototype and video |
| 4 | Working technical demo + recording plan | Working technical demo |

The codes (`diagram-walkthrough`, `simulated-prototype`, `working-demo`) stay.

## Above the approval of a plan

| | |
| --- | --- |
| Question | Is exactly one of three mechanics confirmed? |
| It fails if | two are confirmed |
| How | a small simulation with invented data, at most 1 hour |
| It can't show | how the real product behaves |

## Above the approval of a storyboard

| Scene | Who does what | What happens |
| --- | --- | --- |
| 1 | Mia taps "Find a backup" | Three people get a message |

## After an experiment

> **Result:** with one step that takes the answers one after another, nobody was confirmed twice. Without it, 19 of 100 were.
> **Not proven:** that the real product behaves like the simulation.
> **Changes in the design:** the decision gets the condition "one step handles all answers".

## Compatibility

Compatibility: every existing call works as before. `--enable` is optional, and `--from-request` accepts more than it
did. Only the words of two demo choices change.
