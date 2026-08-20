"""Command-line interface for local and automated execution."""

from __future__ import annotations

import argparse
import json

import pandas as pd

from fraud_engine.data import SyntheticDataConfig, generate_transactions, save_transactions
from fraud_engine.pipeline import run_demo, run_training_pipeline, score_file


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraud-engine", description="Transactional risk scoring for compliance operations."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    demo = commands.add_parser("demo", help="Run a reproducible end-to-end demonstration.")
    demo.add_argument("--output-dir", default="artifacts/demo")
    demo.add_argument("--transactions", type=int, default=8_000)
    demo.add_argument("--customers", type=int, default=300)
    demo.add_argument("--seed", type=int, default=42)

    generate = commands.add_parser("generate", help="Generate a labeled synthetic dataset.")
    generate.add_argument("--output", default="data/raw/transactions.csv")
    generate.add_argument("--transactions", type=int, default=8_000)
    generate.add_argument("--customers", type=int, default=300)
    generate.add_argument("--seed", type=int, default=42)

    train = commands.add_parser("train", help="Train and validate from a labeled CSV file.")
    train.add_argument("--input", required=True)
    train.add_argument("--output-dir", default="artifacts/model")

    score = commands.add_parser("score", help="Score a CSV file with a fitted model.")
    score.add_argument("--input", required=True)
    score.add_argument("--model", required=True)
    score.add_argument("--output", default="artifacts/scored_transactions.csv")
    return parser


def main() -> None:
    """Dispatch a CLI command and print its primary result."""
    args = _parser().parse_args()
    if args.command == "demo":
        metrics = run_demo(
            args.output_dir,
            SyntheticDataConfig(
                transactions=args.transactions,
                customers=args.customers,
                random_state=args.seed,
            ),
        )
        print(json.dumps(metrics, indent=2, default=str))
    elif args.command == "generate":
        config = SyntheticDataConfig(
            transactions=args.transactions, customers=args.customers, random_state=args.seed
        )
        print(save_transactions(generate_transactions(config), args.output))
    elif args.command == "train":
        metrics = run_training_pipeline(pd.read_csv(args.input), args.output_dir)
        print(json.dumps(metrics, indent=2, default=str))
    elif args.command == "score":
        print(score_file(args.input, args.model, args.output))


if __name__ == "__main__":
    main()
