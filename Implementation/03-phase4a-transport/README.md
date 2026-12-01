# 03 — Phase 4a: eBGP transport with two providers (Step 6, provider edge)

Scope: ISP1 (AS 65100), ISP2 (AS 65200) and the three edge routers (HQ AS 65010, HN AS 65020, DN AS 65030); links L08/09, L17/18, L26/27, L37 and L38.

## Configuration applied
`CLI-Reference/04a-transport/<host>.cfg` on the five routers, without rejected commands, saved with `write memory`. On IOSv the interfaces are numbered `Gi0/0`–`Gi0/7`; the ISP1 port towards INET-PC (P05, L38) is `Gi0/4`.

## Design
- Each edge maintains two eBGP transport sessions: to ISP1 (`192.0.2.x/30`) and to ISP2 (`198.51.100.x/30`). ISP1 and ISP2 peer over `203.0.113.0/30`; INET-PC is attached to ISP1 on `203.0.113.4/30`.
- Edges advertise **no** prefixes to the providers (`prefix-list NONE out`) and accept only transport `/30`s and the Internet prefix (`ISP1-CUSTOMER` / `ISP2-CUSTOMER in`). Private prefixes are exchanged exclusively through the encrypted overlay (Phase 4b).
- ISP1 is the preferred provider: `route-map TVI-LP200` (local preference 200) for ISP1, 100 for ISP2.
- Providers filter strictly: only the declared transport prefixes are accepted and advertised; ISP2 learns the Internet prefix through ISP1.

## Verification (`evidence/`)
| Acceptance gate | Result |
|---|---|
| Seven IPv4 transport sessions Established | ISP1: 4 sessions (three edges + ISP2), ISP2: 4 sessions (three edges + ISP1) — seven distinct sessions, all Established |
| No private prefixes at the providers | ISP1/ISP2 BGP tables contain only `192.0.2.0/30`, `.4/30`, `.8/30`, `198.51.100.0/30`, `.4/30`, `.8/30`, `203.0.113.4/30` |
| Interface-sourced pings to the provider peers | HQ-EDGE1 `ping 192.0.2.2 source Gi0/2`, `198.51.100.2 source Gi0/3`, `203.0.113.6`: 100 % |
| ISP2 learns the Internet prefix only through ISP1 | ISP2: `203.0.113.4/30 via 203.0.113.1`, AS path `65100` |
| Edges prefer ISP1 | HQ-EDGE1: `203.0.113.4/30` best via `192.0.2.2` (LocPrf 200), backup via ISP2 (AS path 65200 65100) |
| INET-PC reachability | `203.0.113.5`, `192.0.2.1/.5/.9`, `198.51.100.1` reachable with 0 % loss; private address `10.10.0.1` unreachable from the Internet, as designed |
