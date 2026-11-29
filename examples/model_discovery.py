"""Model discovery example via Omega models endpoint."""

import os
from exergynet import ExergyNetClient


def main() -> None:
    with ExergyNetClient(api_key=os.environ["EXERGYNET_API_KEY"]) as client:
        catalog = client.omega_models()
        for model in catalog.models:
            print(model)


if __name__ == "__main__":
    main()
