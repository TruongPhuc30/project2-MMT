####################################################
# LSrouter.py
# Name: TruongPhuc30
# HUID: 24020606
#####################################################

import heapq
import json
from packet import Packet
from router import Router


class LSrouter(Router):
    """Link state routing protocol implementation.

    Add your own class fields and initialization code (e.g. to create forwarding table
    data structures). See the `Router` base class for docstrings of the methods to
    override.
    """

    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)  # Initialize base class - DO NOT REMOVE
        self.heartbeat_time = heartbeat_time
        self.last_time = 0
        self.seq_num = 0
        self.neighbors = {}  # port -> (endpoint, cost)
        self.lsdb = {self.addr: (0, {})}  # origin_addr -> (seq_num, {nbr_addr: cost})
        self.forwarding_table = {}  # dst_addr -> port

    def _build_own_links(self):
        """Return {endpoint: min_cost} and {endpoint: best_port} from active links."""
        links = {}
        nbr_to_port = {}
        for port, (endpoint, cost) in sorted(self.neighbors.items()):
            if endpoint not in links or cost < links[endpoint]:
                links[endpoint] = cost
                nbr_to_port[endpoint] = port
        return links, nbr_to_port

    def _recompute_forwarding_table(self):
        """Compute shortest-path forwarding table from LSDB using Dijkstra."""
        _, nbr_to_port = self._build_own_links()
        dist = {self.addr: 0}
        first_hop = {}
        pq = [(0, self.addr)]

        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, float("inf")):
                continue
            _, adj = self.lsdb.get(u, (0, {}))
            for v, weight in sorted(adj.items()):
                nd = d + weight
                if nd < dist.get(v, float("inf")):
                    dist[v] = nd
                    first_hop[v] = v if u == self.addr else first_hop[u]
                    heapq.heappush(pq, (nd, v))

        self.forwarding_table = {
            dst: nbr_to_port[hop]
            for dst, hop in first_hop.items()
            if hop in nbr_to_port
        }

    def _flood_lsp(self, origin, seq, links, exclude_port=None):
        """Flood a link-state packet to all neighbors except exclude_port."""
        payload = json.dumps({"origin": origin, "seq": seq, "links": links})
        for port, (nbr, _) in list(self.neighbors.items()):
            if port == exclude_port:
                continue
            pkt = Packet(Packet.ROUTING, self.addr, nbr, content=payload)
            self.send(port, pkt)

    def _broadcast_own_lsp(self):
        """Increment sequence number, update own LSDB entry, and flood to neighbors."""
        self.seq_num += 1
        own_links, _ = self._build_own_links()
        self.lsdb[self.addr] = (self.seq_num, own_links)
        self._flood_lsp(self.addr, self.seq_num, own_links)

    def handle_packet(self, port, packet):
        """Process incoming packet."""
        if packet.is_traceroute:
            out_port = self.forwarding_table.get(packet.dst_addr)
            if out_port is not None:
                self.send(out_port, packet)
        else:
            if port not in self.neighbors:
                return
            data = json.loads(packet.content)
            origin = data["origin"]
            seq = data["seq"]
            links = data["links"]

            cur_seq, cur_links = self.lsdb.get(origin, (-1, None))
            if seq <= cur_seq:
                return

            self.lsdb[origin] = (seq, links)
            if links != cur_links:
                self._recompute_forwarding_table()
            self._flood_lsp(origin, seq, links, exclude_port=port)

    def handle_new_link(self, port, endpoint, cost):
        """Handle new link."""
        self.neighbors[port] = (endpoint, cost)
        # Synchronize existing LSDB entries to the newly connected neighbor
        for origin, (seq, links) in list(self.lsdb.items()):
            if origin != self.addr:
                payload = json.dumps({"origin": origin, "seq": seq, "links": links})
                self.send(port, Packet(Packet.ROUTING, self.addr, endpoint, content=payload))
        self._broadcast_own_lsp()
        self._recompute_forwarding_table()

    def handle_remove_link(self, port):
        """Handle removed link."""
        self.neighbors.pop(port, None)
        self._broadcast_own_lsp()
        self._recompute_forwarding_table()

    def handle_time(self, time_ms):
        """Handle current time."""
        if time_ms - self.last_time >= self.heartbeat_time:
            self.last_time = time_ms
            self._broadcast_own_lsp()

    def __repr__(self):
        """Representation for debugging in the network visualizer."""
        return f"LSrouter(addr={self.addr}, seq={self.seq_num}, ft={self.forwarding_table})"
