"""Persistent xLMP memory ingest and bounded query example."""

import os
from exergynet import ExergyNetClient


def main() -> None:
    with ExergyNetClient(api_key=os.environ["EXERGYNET_API_KEY"]) as client:
        ingested = client.xlmp_ingest(
            "Session 1: Target throughput milestone is 1200 tok/s.",
            filename="session_notes.txt",
        )
        root = ingested.root
        print("Committed root:", root)
        if root:
            res = client.xlmp_zk_query(xlmp_root=root, query="What is the target throughput milestone?")
            print("Result:", res.journal)
            print("Seal:", res.seal)


if __name__ == "__main__":
    main()
