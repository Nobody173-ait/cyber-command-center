import ipaddress

PLUGIN_META = {
    "id": "subnet_calc",
    "name": "CIDR / Subnet Calculator",
    "category": "network",
    "version": "1.0.0",
    "description": "คำนวณช่วง IP, Network, Broadcast, Netmask และสถานะ Private/Public ของ CIDR เช่น 192.168.1.0/24",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "IP / CIDR", "placeholder": "192.168.1.0/24", "help": "ระบุ IP หรือ CIDR เช่น 192.168.1.10/24"}
    ],
}


def run(params: dict) -> dict:
    net = ipaddress.ip_network(params["target"].strip(), strict=False)
    hosts = list(net.hosts()) if net.num_addresses <= 65536 else []
    return {
        "cidr": str(net),
        "version": f"IPv{net.version}",
        "network_address": str(net.network_address),
        "broadcast_address": str(getattr(net, "broadcast_address", "-")),
        "netmask": str(net.netmask),
        "total_addresses": net.num_addresses,
        "usable_hosts": len(hosts) if hosts else max(0, net.num_addresses - 2),
        "first_host": str(hosts[0]) if hosts else "-",
        "last_host": str(hosts[-1]) if hosts else "-",
        "is_private": net.is_private,
    }
