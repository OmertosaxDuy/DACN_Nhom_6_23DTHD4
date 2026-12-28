"""Small curated retrieval index; knowledge, not observed evidence or gold labels.

ATT&CK references describe techniques, not a one-to-one mapping to DACN labels.
Retrieved notes must never authorize a tool action.
"""
import re

CARDS = (
    ("T1082", "https://attack.mitre.org/techniques/T1082/", "uname hostname lsb_release os-release cpu memory architecture version", "System information queries concern OS or hardware; requesting information does not prove successful discovery."),
    ("T1083", "https://attack.mitre.org/techniques/T1083/", "ls find tree grep egrep stat directory file path", "Filesystem enumeration and searching differ from modifying files; a filename alone does not establish its contents."),
    ("T1087", "https://attack.mitre.org/techniques/T1087/", "account user users passwd getent identity login", "Account enumeration concerns identities and accounts, not necessarily their authentication secrets."),
    ("T1046", "https://attack.mitre.org/techniques/T1046/", "network service port socket nmap scan ss netstat", "Network service discovery concerns identifying reachable services; a script name alone cannot prove scanning."),
    ("T1526", "https://attack.mitre.org/techniques/T1526/", "cloud aws azure gcp service resource", "Cloud service enumeration is distinct from reading cloud credentials; DACN cloud_discovery is a broader local category."),
    ("DACN-resource-policy", "local taxonomy", "cat head tail less more sed shadow credential password secret config database cloud", "Classify the observed operation and its actual operand. Do not equate a basename with a sensitive absolute path, or infer contents, cwd, or success. Printing a name is not reading it."),
)

def retrieve_notes(command, limit=2):
    """Deterministic lexical retrieval; no network, model calls or extra index."""
    tokens = set(re.findall(r"[a-z0-9_]+", command.lower()))
    ranked = sorted(
        ((len(tokens.intersection(keywords.split())), index, card)
         for index, card in enumerate(CARDS)
         for keywords in (card[2],)),
        key=lambda row: (-row[0], row[1]),
    )
    return [{"id": card[0], "source": card[1], "note": card[3]}
            for score, _, card in ranked[:max(0, min(limit, 2))] if score > 0]
