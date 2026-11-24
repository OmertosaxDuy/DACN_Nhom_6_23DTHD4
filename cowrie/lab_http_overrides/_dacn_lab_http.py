"""Explicit HTTP fixture exception for this isolated DACN lab."""
import re


def lab_fixture_address(url, method="get"):
    if method != "get":
        return None
    if isinstance(url, bytes):
        try:
            url = url.decode("ascii")
        except UnicodeDecodeError:
            return None
    if not isinstance(url, str):
        return None
    if re.fullmatch(
        r"http://192\.168\.255\.130:8001/payload_DACN_[A-F0-9]{12}\.sh",
        url,
    ) is None:
        return None
    return "192.168.255.130"
