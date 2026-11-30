"""
cli.py: the live demo. Type an idea, watch the router handle it.

Usage (after `pip install -e .`; `python -m use_case_router` works the same as `use-case-router`):
  use-case-router                                    # asks you to type a request
  use-case-router "Can AI clean up my survey data?"  # runs one request
  use-case-router --verbose "..."                    # also shows the redacted text, card, and review decision

Cards that need review stop and ask you to approve them (you play the human checkpoint).
"""

import argparse


def main():
    parser = argparse.ArgumentParser(prog="use-case-router", description="Route an AI idea: reuse, adapt, build, or escalate.")
    parser.add_argument("request", nargs="*", help="the idea, in plain English (prompted for if omitted)")
    parser.add_argument("--verbose", action="store_true", help="show the redacted text, card, and review decision")
    args = parser.parse_args()

    # WHY import here: --help should work without an API key
    from use_case_router.pipeline import triage_request

    verbose = args.verbose
    text = " ".join(args.request).strip()
    if not text:
        text = input("Describe your AI idea: ").strip()
    if not text:
        print("No request given.")
        return

    result = triage_request(text, request_id="demo", interactive=True, verbose=verbose)
    print("\nReply to colleague:\n" + result["reply"])
    print(f"\nStatus: {result['status']}")


if __name__ == "__main__":
    main()
