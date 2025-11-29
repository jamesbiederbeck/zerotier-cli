"""Custom completers for ztcli arguments using cached data"""

import sys
from pathlib import Path


def complete_network_ids():
    """Return cached network IDs for completion"""
    try:
        from ztcli.cache import ZeroTierCache
        cache = ZeroTierCache()
        network_ids = cache.get_network_ids()
        cache.close()
        return network_ids
    except:
        return []


def complete_member_ids(network_id):
    """Return cached member IDs for a specific network"""
    try:
        from ztcli.cache import ZeroTierCache
        cache = ZeroTierCache()
        member_ids = cache.get_member_ids(network_id)
        cache.close()
        return member_ids
    except:
        return []
