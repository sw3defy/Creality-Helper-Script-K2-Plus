"""Print a separate-desktop HelixScreen launch plan without contacting a printer."""

import argparse
import ipaddress
import re
import shlex


def moonraker_endpoint(host):
    """Accept only a bare host; keep credentials and arbitrary URLs out of plans."""
    if not isinstance(host, str) or not host or host != host.strip():
        raise ValueError("Enter a bare printer hostname or IP address.")
    if any(c in host for c in "/@%?#\\"):
        raise ValueError("URLs, credentials, paths and scoped addresses are not accepted.")
    address = host[1:-1] if host.startswith("[") and host.endswith("]") else host
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        labels = host.split(".")
        if (len(host) > 253 or all(label.isdigit() for label in labels)
                or not all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                           for label in labels)):
            raise ValueError("Enter a valid bare hostname or IP address without a port.")
        authority = host.lower()
    else:
        if host.startswith("[") and parsed.version != 6:
            raise ValueError("Brackets are only valid for IPv6 addresses.")
        authority = "[{}]".format(parsed) if parsed.version == 6 else str(parsed)
    return "ws://{}:7125".format(authority)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="bare printer hostname or IP address")
    args = parser.parse_args(argv)
    try:
        endpoint = moonraker_endpoint(args.host)
    except ValueError as exc:
        parser.error(str(exc))
    print(shlex.join(["helix-screen", "--moonraker", endpoint]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
