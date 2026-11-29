"""ExergyNet Python SDK quickstart (requires EXERGYNET_API_KEY env var)."""

import os
from exergynet import ExergyNetClient


def main() -> None:
    api_key = os.environ["EXERGYNET_API_KEY"]
    base_url = os.environ.get("EXERGYNET_BASE_URL", "https://portal.exergynet.org")
    with ExergyNetClient(api_key=api_key, base_url=base_url) as client:
        health = client.health()
        print("Portal health:", health.ok, health.service)
        profile = client.developer_me()
        print("Developer:", profile.id, "Balance USD:", profile.usdc_balance_usd)


if __name__ == "__main__":
    main()
