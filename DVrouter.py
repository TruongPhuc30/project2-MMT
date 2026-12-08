####################################################
# DVrouter.py
# Name: TruongPhuc30
# HUID: 24020606
#####################################################

import json
from packet import Packet
from router import Router


class DVrouter(Router):
    """Distance vector routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    INFINITY = 16

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        self.neighbors = {}  # port -> (endpoint, cost)
        self.neighbor_dvs = {}  # neighbor_addr -> {dst_addr: cost}
        self.dv = {self.addr: (0, None)}  # dst_addr -> (cost, next_hop_port)
        self.forwarding_table = {}  # dst_addr -> port

    def _recompute(self):
        """Recompute distance vector and forwarding table via Bellman-Ford.

        Returns True if the router's distance vector changed.
        """
        destinations = {self.addr}
        for endpoint, _ in self.neighbors.values():
            destinations.add(endpoint)
        for nbr_dv in self.neighbor_dvs.values():
            destinations.update(nbr_dv.keys())

        new_dv = {self.addr: (0, None)}
        sorted_neighbors = sorted(self.neighbors.items())

        for dst in destinations:
            if dst == self.addr:
                continue
            best_cost = self.INFINITY
            best_port = None
            for port, (nbr, link_cost) in sorted_neighbors:
                if nbr == dst:
                    cand_cost = link_cost
                elif nbr in self.neighbor_dvs:
                    nbr_cost = self.neighbor_dvs[nbr].get(dst, self.INFINITY)
                    cand_cost = link_cost + nbr_cost
                else:
                    continue

                if cand_cost < best_cost:
                    best_cost = cand_cost
                    best_port = port

            if best_cost < self.INFINITY and best_port is not None:
                new_dv[dst] = (best_cost, best_port)

        changed = new_dv != self.dv
        self.dv = new_dv
        self.forwarding_table = {
            dst: port
            for dst, (_, port) in new_dv.items()
            if port is not None
        }
        return changed

    def _broadcast_dv(self):
        """Broadcast this router's distance vector to all neighbors with poisoned reverse."""
        for port, (nbr, _) in list(self.neighbors.items()):
            advertised = {}
            for dst, (cost, next_port) in self.dv.items():
                # Poisoned reverse: advertise infinity back to the next-hop neighbor
                if dst != self.addr and next_port == port:
                    advertised[dst] = self.INFINITY
                else:
                    advertised[dst] = cost
            pkt = Packet(
                Packet.ROUTING,
                self.addr,
                nbr,
                content=json.dumps(advertised),
            )
            self.send(port, pkt)

    def handle_packet(self, port, packet):
        """Process incoming packet."""
        if packet.is_traceroute:
            out_port = self.forwarding_table.get(packet.dst_addr)
            if out_port is not None:
                self.send(out_port, packet)
        else:
            if port not in self.neighbors:
                return
            sender = packet.src_addr
            received_dv = json.loads(packet.content)
            if self.neighbor_dvs.get(sender) != received_dv:
                self.neighbor_dvs[sender] = received_dv
                if self._recompute():
                    self._broadcast_dv()

    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        self.neighbors[port] = (endpoint, cost)
        self._recompute()
        self._broadcast_dv()

    def handle_remove_link(self, port):
        """Handle removed link."""
        if port in self.neighbors:
            nbr, _ = self.neighbors.pop(port)
            if not any(ep == nbr for ep, _ in self.neighbors.values()):
                self.neighbor_dvs.pop(nbr, None)
        self._recompute()
        self._broadcast_dv()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            self._broadcast_dv()

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        return f"DVrouter(addr={self.addr}, dv={self.dv})"
