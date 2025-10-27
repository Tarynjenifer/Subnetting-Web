# backend/vlsm.py
import ipaddress
from typing import List, Dict, Tuple

def smallest_prefix_for_hosts(hosts_needed:int) -> int:
    # need hosts + 2 (network & broadcast)
    needed = hosts_needed + 2
    for prefix in range(32, -1, -1):
        size = 2 ** (32 - prefix)
        if size >= needed:
            return prefix
    raise ValueError("Too many hosts")

def allocate_first_fit(network_cidr: str, host_requirements: List[int]) -> List[Dict]:
    """
    Allocate using a simple first-fit strategy (largest first).
    Returns allocations ordered by allocation time.
    """
    base_net = ipaddress.ip_network(network_cidr)
    # sort descending
    reqs = sorted(host_requirements, reverse=True)

    allocations = []
    # keep a list of free blocks as (start_int, prefix_length)
    free_blocks: List[Tuple[int,int]] = [(int(base_net.network_address), base_net.prefixlen)]

    for hosts in reqs:
        pref = smallest_prefix_for_hosts(hosts)
        assigned = False

        # scan free blocks for first-fit
        for i, (start_int, free_prefix) in enumerate(free_blocks):
            # try to fit a block with prefix `pref` somewhere inside this free block
            free_size = 2 ** (32 - free_prefix)
            block_size = 2 ** (32 - pref)
            if block_size <= free_size:
                # align the candidate to `pref` boundary starting at start_int
                candidate_net = ipaddress.ip_network((start_int, pref), strict=False)
                # ensure candidate lies within free block
                free_net = ipaddress.ip_network((start_int, free_prefix), strict=False)
                if candidate_net.network_address >= free_net.network_address and candidate_net.broadcast_address <= free_net.broadcast_address:
                    # allocate candidate
                    allocations.append({
                        "subnet": str(candidate_net.with_prefixlen),
                        "network_address": str(candidate_net.network_address),
                        "broadcast_address": str(candidate_net.broadcast_address),
                        "total_addresses": block_size,
                        "usable_addresses": max(0, block_size - 2),
                        "hosts_needed": hosts
                    })
                    assigned = True
                    # update free_blocks: replace current free block with remaining parts (before/after)
                    before_start = free_net.network_address
                    before_end = candidate_net.network_address - 1
                    after_start = candidate_net.broadcast_address + 1
                    after_end = free_net.broadcast_address

                    new_free = []
                    if int(before_end) >= int(before_start):
                        # compute prefix(es) for before segment using ipaddress.summarize_address_range
                        for net in ipaddress.summarize_address_range(before_start, before_end):
                            new_free.append((int(net.network_address), net.prefixlen))
                    if int(after_end) >= int(after_start):
                        for net in ipaddress.summarize_address_range(after_start, after_end):
                            new_free.append((int(net.network_address), net.prefixlen))
                    # replace the taken free block with new fragments
                    free_blocks.pop(i)
                    # insert new_free blocks at position i (maintain order)
                    for nb in reversed(new_free):
                        free_blocks.insert(i, nb)
                    break

        if not assigned:
            raise ValueError(f"Cannot allocate subnet for hosts={hosts} in {network_cidr}. Insufficient space or fragmentation.")

    return allocations

def summarize_cidrs(subnet_list: List[str]) -> List[str]:
    """
    Take a list of subnet strings (e.g. ['10.0.0.0/26', '10.0.0.64/26']) and try to aggregate them.
    Returns a list of summarized CIDRs.
    """
    nets = [ipaddress.ip_network(s) for s in subnet_list]
    # sort by network address
    nets = sorted(nets, key=lambda n: int(n.network_address))
    summarized = list(ipaddress.collapse_addresses(nets))
    return [str(n.with_prefixlen) for n in summarized]

def utilization_report(base_network: str, allocations: List[Dict]) -> Dict:
    base = ipaddress.ip_network(base_network)
    total_addresses = base.num_addresses
    used = sum(a["total_addresses"] for a in allocations)
    hosts_requested = sum(a["hosts_needed"] for a in allocations)
    return {
        "base_network": base_network,
        "total_addresses": total_addresses,
        "used_addresses": used,
        "free_addresses": total_addresses - used,
        "hosts_requested": hosts_requested,
        "utilization_percent": round(used / total_addresses * 100, 2)
    }
def generate_routing_table(allocations: List[Dict]) -> List[Dict]:
    # simple router entries: route to each subnet via its network address
    routing = []
    for a in allocations:
        routing.append({
            "destination": a["subnet"],
            "next_hop": None,  # in real sim you'd compute next hop
            "metric": 1
        })
    return routing
