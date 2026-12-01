# 06 — Phase 5: Quality of service for voice across the WAN (Step 8)

Scope: HQ-EDGE1 and HN-EDGE1 (measurement path HN → HQ). Files: `CLI-Reference/05-qos-SUBSTITUTE-LEASES`, [`lab-scaled-policy.cfg`](lab-scaled-policy.cfg). Method based on `Baseline/Phase5/Testing/traffic-lab.md`.

## Configuration applied
| Step | Result |
|---|---|
| Measurement hosts moved to VLAN 60 (Voice) with new leases | HQ-PC `10.10.24.169`, HN-PC `10.20.18.168`; snooping bindings present in VLAN 60 |
| Lease placeholders substituted and 05-qos applied to both edges | Applied without rejected commands (substituted files kept on the EVE-NG host only) |
| Lab rates applied (`lab-scaled-policy.cfg`) | Shaper 512 kbps, priority 160 kbps, AF31 bandwidth 120 kbps |
| Hosts returned to their user VLANs; `write memory` | Done |

## Design
- **Marking at the edge ingress** (`LAB-MARK`, input on Gi0/0 and Gi0/1 towards the gateways): UDP 5004 → EF, UDP 5006 → AF31, UDP 5201 → default. The voice and video ACLs start with `deny ip any any fragments`: non-initial fragments carry no port information and would otherwise match the port-based entries on Layer 3 information alone.
- **Queuing at the provider egress** (Gi0/2, Gi0/3): `LAB-PARENT` shaper with child `LAB-CHILD` — EF `priority` (LLQ), AF31 `bandwidth` (CBWFQ), class-default `fair-queue`.
- **Control policy** `LAB-CONTROL`: the same shaper without the child policy.
- **Marking across the tunnel:** GRE and IPsec copy the inner DSCP to the outer header. A capture on L17 (HN-EDGE1 ↔ ISP1) shows `ESP ... tos 0xb8`, i.e. EF (`evidence/runs/L17-esp-dscp-ef.txt`).
- **Rate dimensioning:** the emulated IOSv-L2 switches forward approximately 1.3 Mbps. The shaper (512 kbps), the priority rate (160 kbps) and the background load (900 kbps, about 1.8 × the shaper) are dimensioned below that capacity so that the WAN shaper is the only congestion point. The output drop counter of the HN-ASW1 uplink is recorded in every run as a control.

## Method
Measurement uses `tools/udp_probe.py`: UDP packets carry a sequence number and a send timestamp; the receiver computes loss and RFC 3550 interarrival jitter without a TCP control channel, so results remain valid when queues are saturated. Orchestration: `tools/qos_probe_run.sh`; summary: `tools/qos_summary.py`.

- Voice: UDP 5004, 50 packets/s × 160 B payload (64 kbps), 30 s.
- Background: UDP 5201, 86 packets/s × 1,300 B payload (≈900 kbps, below the tunnel MTU of 1400 B), 40 s, starting 4 s before the voice flow.
- Scenario A: voice only, `LAB-PARENT`. Scenario B: voice and background, `LAB-CONTROL`. Scenario C: voice and background, `LAB-PARENT`. Three runs each.

## Results (`evidence/runs/`)
| Run | Voice loss % | Voice jitter ms | Background loss % | HN-EDGE1 Gi0/2 policy counters |
|---|---|---|---|---|
| A1 | 0.00 | 6.13 | — | EF 1,505 packets / 0 drops |
| A2 | 0.00 | 5.36 | — | EF 1,505 / 0 |
| A3 | 0.00 | 3.89 | — | EF 1,505 / 0 |
| B1 | 62.20 | 18.23 | 60.5 | class-default 5,008 packets / 3,045 drops |
| B2 | 56.80 | 13.02 | 57.4 | class-default 2,905 / 1,613 |
| B3 | 58.53 | 15.81 | 56.1 | class-default 4,084 / 2,376 |
| C1 | 0.00 | 3.26 | 85.9 | EF 1,108 / 0; class-default drops 1,742 |
| C2 | 0.00 | 3.85 | 88.5 | EF 1,505 / 0; class-default drops 2,292 |
| C3 | 0.00 | 5.35 | 88.1 | EF 1,505 / 0; class-default drops 2,135 |

HN-ASW1 uplink output drops: 0 in all nine runs.

**Interpretation.** Under the same shaper and offered load, the voice flow loses 57–62 % of its packets with 13–18 ms jitter when all traffic shares one queue (B). With LLQ/CBWFQ (C) the voice flow suffers no loss and its jitter (3–5 ms) equals the uncongested case (A); the excess load is absorbed entirely by the background class. The EF packet counter of C1 is sampled shortly after the run and is updated with a delay by IOSv under load; the receiver confirms 1,500/1,500 voice packets.

## Notes
- Measured direction: HN → HQ over ISP1 (Tunnel100).
- The voice flow is a UDP stream with voice-like packet size and rate; it does not involve SIP signalling or RTP.
