"""Create the tracker tables and index."""
import argparse
from pathlib import Path

if __package__:
    from .scraper import DEFAULT_DB, init_db
else:
    from scraper import DEFAULT_DB, init_db


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args(argv)
    init_db(args.db)
    print(f"Database ready at {args.db}")


if __name__ == "__main__":
    main()
