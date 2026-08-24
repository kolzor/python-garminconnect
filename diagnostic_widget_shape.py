"""One-shot local Garmin widget-shape diagnostic."""

from __future__ import annotations

import getpass
import logging
import os
import sys

from garminconnect import Garmin


def main() -> int:
    """Run one local-only widget-shape observation."""
    logging.disable(logging.CRITICAL)
    os.environ["GARMIN_WIDGET_SHAPE_DIAGNOSTIC"] = "1"
    email = input()
    password = getpass.getpass("")
    client = Garmin(email, password, return_on_mfa=True)
    client.client.skip_strategies = {
        "mobile+cffi",
        "mobile+requests",
        "portal+cffi",
        "portal+requests",
    }
    try:
        client.login()
    except Exception:
        if os.environ.get("GARMIN_WIDGET_SHAPE_DIAGNOSTIC_EMITTED") != "1":
            print(  # noqa: T201 - approved five-field local diagnostic output only
                "\n".join(
                    (
                        "widget_page_observed=false",
                        "widget_otp_input_present=false",
                        "widget_challenge_fields_present=false",
                        "widget_service_ticket_present=false",
                        "widget_shape_class=connection",
                    )
                )
            )
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
