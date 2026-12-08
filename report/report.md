# CS 145 Project 2

## Author and collaborators
### Author name
Cao Đặng Trường Phúc (`caodangtruongphuc3006@gmail.com`)

### Collaborators
None

## Report
Implemented both intra-domain routing protocols in `DVrouter.py` and `LSrouter.py` using only the allowed `Router` (`self.send`, `self.addr`) and `Packet` (`Packet.ROUTING`, `src_addr`, `dst_addr`, `content`) interfaces:

### 1. Distance-Vector Routing (`DVrouter.py`)
* Maintained active link states (`neighbors`), received neighbor distance vectors (`neighbor_dvs`), local distance vector (`dv`), and forwarding table (`forwarding_table`).
* Used Bellman-Ford (`_recompute`) to compute lowest-cost paths to both directly connected clients and remote destinations, with `INFINITY = 16` to prevent count-to-infinity.
* Applied **Poisoned Reverse** in `_broadcast_dv` (advertising `INFINITY` back on the next-hop port for non-local destinations) and sent periodic updates every `heartbeat_time` milliseconds (`handle_time`).

### 2. Link-State Routing (`LSrouter.py`)
* Maintained a Link-State Database (`lsdb`) mapping each router address to `(seq_num, {neighbor: cost})` and monotonically increasing `self.seq_num`.
* Discarded stale link-state packets (`seq <= cur_seq`), updated `lsdb`, and reliably flooded new LSPs to all other neighbors (`_flood_lsp`). Synchronized existing `lsdb` entries when a new link comes up (`handle_new_link`) and sent periodic LSP heartbeats (`handle_time`).
* Recomputed shortest paths from `self.addr` using Dijkstra's algorithm (`heapq` in `_recompute_forwarding_table`) to update `forwarding_table`.

### Verification
All 6 provided network simulations (static and dynamic link-event topologies) passed for both implementations (`12/12` total):
* `01_small_net.json` (DV & LS): `SUCCESS: All Routes correct!`
* `02_small_net_events.json` (DV & LS): `SUCCESS: All Routes correct!`
* `03_pg244_net.json` (DV & LS): `SUCCESS: All Routes correct!`
* `04_pg244_net_events.json` (DV & LS): `SUCCESS: All Routes correct!`
* `05_pg242_net.json` (DV & LS): `SUCCESS: All Routes correct!`
* `06_pg242_net_events.json` (DV & LS): `SUCCESS: All Routes correct!`

## Citations
* Course textbook and project starter code / documentation (`README.md`).

## Grading notes (if any)
* Modified only `DVrouter.py`, `LSrouter.py`, and `report/report.md` (all simulator files remain unmodified).

## Extra credit attempted (if any)
* Implemented and verified **both** `DVrouter.py` (Distance-Vector) and `LSrouter.py` (Link-State) for the +20 bonus points.
