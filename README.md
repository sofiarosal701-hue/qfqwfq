# qfqwfq

This repo now includes a lightweight "better stockfish" style chess engine:

- `better_stockfish.py`: alpha-beta (negamax) search with:
  - move ordering (captures, promotions, checks),
  - quiescence search on capture sequences,
  - transposition table,
  - iterative deepening.

> Note: this is **not** stronger than official Stockfish. It's a compact baseline engine.

## Run

```bash
pip install -r requirements.txt
python better_stockfish.py "r1bqkbnr/pppp1ppp/2n5/4p3/8/2N5/PPPPPPPP/R1BQKBNR w KQkq - 2 2" --depth 4
```

The script prints output in this form:

```text
bestmove g1f3 score 24
```
