"""Air-gapped network egress guard and host allowlist enforcement."""

from urllib.parse import urlparse
from typing import List, Set, Dict, Any
import ipaddress


class EgressViolation(Exception):
    """Raised when an egress network policy is violated."""
    pass


class EgressGuard:
    """Intercepts and validates every network request issued by the browser runner."""

    def __init__(
        self,
        allowed_hosts: List[str],
        blocked_hosts: List[str] = None,
        block_metadata: bool = True,
    ):
        self.allowed_hosts: Set[str] = {h.lower() for h in allowed_hosts}
        self.blocked_hosts: Set[str] = {h.lower() for h in (blocked_hosts or [])}
        self.block_metadata = block_metadata
        self.violations: List[Dict[str, Any]] = []

    def is_url_allowed(self, url: str) -> bool:
        """Determines whether a URL is permissible under the air-gap policy."""
        try:
            parsed = urlparse(url)
            # data: and about: and blob: URLs are internal to the browser engine
            if parsed.scheme in ("data", "about", "blob"):
                return True

            hostname = parsed.hostname
            if not hostname:
                return False

            hostname = hostname.lower()

            # 1. Check explicit blacklisted hosts (cloud metadata)
            if hostname in self.blocked_hosts:
                return False

            # Check metadata IP
            if self.block_metadata:
                if hostname == "169.254.169.254" or hostname == "metadata.google.internal":
                    return False
                try:
                    ip = ipaddress.ip_address(hostname)
                    if ip.is_link_local:
                        return False
                except ValueError:
                    pass

            # 2. Check explicit allowlist
            if hostname in self.allowed_hosts:
                return True

            # Match wildcard/subdomain (e.g. *.localhost)
            for allowed in self.allowed_hosts:
                if allowed.startswith("*.") and hostname.endswith(allowed[2:]):
                    return True

            return False
        except Exception:
            return False

    async def attach_to_context(self, context) -> None:
        """Attaches route interception to a Playwright BrowserContext."""
        async def route_handler(route):
            request = route.request
            url = request.url

            if self.is_url_allowed(url):
                await route.continue_()
            else:
                violation = {
                    "url": url,
                    "method": request.method,
                    "resource_type": request.resource_type,
                    "headers": dict(request.headers),
                }
                self.violations.append(violation)
                # Fail closed: reject request immediately
                await route.abort("blockedbyclient")

        await context.route("**/*", route_handler)
