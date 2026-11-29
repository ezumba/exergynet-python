"""Account balance and usage statistics reporting example."""

import os
from exergynet import ExergyNetClient


def main() -> None:
    with ExergyNetClient(api_key=os.environ["EXERGYNET_API_KEY"]) as client:
        me = client.developer_me()
        stats = client.developer_stats()
        print("Active:", me.active, "Micro-USDC:", me.usdc_micro_balance)
        print("Total jobs:", stats.total_jobs, "Total tokens:", stats.total_tokens)


if __name__ == "__main__":
    main()
