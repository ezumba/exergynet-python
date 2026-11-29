"""Vanguard inference example."""

import os
from exergynet import ExergyNetClient


def main() -> None:
    with ExergyNetClient(api_key=os.environ["EXERGYNET_API_KEY"]) as client:
        completion = client.chat_completions(
            model="vanguard-standard",
            messages=[{"role": "user", "content": "Summarize ExergyNet in one sentence."}],
            max_tokens=128,
        )
        print(completion.choices[0].message.content)
        print("Usage:", completion.normalized_usage())


if __name__ == "__main__":
    main()
