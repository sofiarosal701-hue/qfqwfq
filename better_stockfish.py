#!/usr/bin/env python3
"""A lightweight chess engine with alpha-beta search.

This is not stronger than the real Stockfish, but it is a meaningful upgrade
from random move selection and can be used as a baseline engine.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

MATE_SCORE = 100_000


@dataclass
class TTEntry:
    depth: int
    score: int
    flag: str
    best_move: Optional[chess.Move]


class BetterStockfish:
    def __init__(self) -> None:
        self.tt: Dict[int, TTEntry] = {}

    def evaluate(self, board: chess.Board) -> int:
        if board.is_checkmate():
            return -MATE_SCORE if board.turn else MATE_SCORE
        if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_draw():
            return 0

        score = 0
        for piece_type, value in PIECE_VALUES.items():
            score += len(board.pieces(piece_type, chess.WHITE)) * value
            score -= len(board.pieces(piece_type, chess.BLACK)) * value

        # Mobility bonus for side to move and penalty for the opponent.
        current_turn = board.turn
        own_mobility = sum(1 for _ in board.legal_moves)
        board.turn = not current_turn
        opp_mobility = sum(1 for _ in board.legal_moves)
        board.turn = current_turn

        score += 3 * (own_mobility - opp_mobility) if board.turn else -3 * (own_mobility - opp_mobility)
        return score if board.turn == chess.WHITE else -score

    def move_ordering_score(self, board: chess.Board, move: chess.Move) -> int:
        score = 0
        if board.is_capture(move):
            victim = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            if victim and attacker:
                score += 10_000 + PIECE_VALUES[victim.piece_type] - PIECE_VALUES[attacker.piece_type]
        if move.promotion:
            score += 8_000 + PIECE_VALUES.get(move.promotion, 0)
        if board.gives_check(move):
            score += 500
        return score

    def ordered_moves(self, board: chess.Board):
        return sorted(board.legal_moves, key=lambda m: self.move_ordering_score(board, m), reverse=True)

    def quiescence(self, board: chess.Board, alpha: int, beta: int) -> int:
        stand_pat = self.evaluate(board)
        if stand_pat >= beta:
            return beta
        if alpha < stand_pat:
            alpha = stand_pat

        for move in self.ordered_moves(board):
            if not board.is_capture(move):
                continue
            board.push(move)
            score = -self.quiescence(board, -beta, -alpha)
            board.pop()

            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        return alpha

    def negamax(self, board: chess.Board, depth: int, alpha: int, beta: int) -> Tuple[int, Optional[chess.Move]]:
        alpha_orig = alpha
        tt_key = board.transposition_key()
        tt_entry = self.tt.get(tt_key)
        if tt_entry and tt_entry.depth >= depth:
            if tt_entry.flag == "EXACT":
                return tt_entry.score, tt_entry.best_move
            if tt_entry.flag == "LOWER":
                alpha = max(alpha, tt_entry.score)
            elif tt_entry.flag == "UPPER":
                beta = min(beta, tt_entry.score)
            if alpha >= beta:
                return tt_entry.score, tt_entry.best_move

        if depth == 0:
            return self.quiescence(board, alpha, beta), None

        if board.is_game_over():
            return self.evaluate(board), None

        best_score = -MATE_SCORE
        best_move: Optional[chess.Move] = None

        moves = list(self.ordered_moves(board))
        if tt_entry and tt_entry.best_move in moves:
            moves.remove(tt_entry.best_move)
            moves.insert(0, tt_entry.best_move)

        for move in moves:
            board.push(move)
            score, _ = self.negamax(board, depth - 1, -beta, -alpha)
            score = -score
            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

            alpha = max(alpha, score)
            if alpha >= beta:
                break

        flag = "EXACT"
        if best_score <= alpha_orig:
            flag = "UPPER"
        elif best_score >= beta:
            flag = "LOWER"

        self.tt[tt_key] = TTEntry(depth=depth, score=best_score, flag=flag, best_move=best_move)
        return best_score, best_move

    def best_move(self, board: chess.Board, max_depth: int = 4) -> Tuple[Optional[chess.Move], int]:
        chosen_move = None
        chosen_score = -MATE_SCORE

        for depth in range(1, max_depth + 1):
            score, move = self.negamax(board, depth, -MATE_SCORE, MATE_SCORE)
            if move is not None:
                chosen_move = move
                chosen_score = score
        return chosen_move, chosen_score


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Select a strong move from a FEN position.")
    parser.add_argument("fen", help="FEN string for the position")
    parser.add_argument("--depth", type=int, default=4, help="Search depth (default: 4)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    board = chess.Board(args.fen)

    engine = BetterStockfish()
    move, score = engine.best_move(board, max_depth=args.depth)

    if move is None:
        print("(no legal moves)")
    else:
        print(f"bestmove {move.uci()} score {score}")


if __name__ == "__main__":
    main()
