# Build runbook — EVE-NG lab `TVI-Compact-20`

This runbook describes the procedure used to build the lab, in deployment order. Each phase ends with an acceptance gate; the corresponding evidence is listed in the phase README under `Implementation/`. Configuration files are applied from the console in privileged EXEC mode, one file at a time, with `Implementation/tools/ios_console.py apply` (which reports every rejected command).

## 0. Preparation
1. Host: VMware Workstation Pro with *Virtualize Intel VT-x/EPT* enabled; Windows Hyper-V and virtualization-based security disabled so that nested virtualization is available.
2. EVE-NG: confirm `/dev/kvm`; install the images `viosl2-152` (IOSv-L2), `vios-159` (IOSv) and `linux-ubuntu-2204` under `/opt/unetlab/addons/qemu/` and run `/opt/unetlab/wrappers/unl_wrapper -a fixpermissions`.
3. Create the 20 nodes with the hostnames of `Build/02-node-inventory.csv` and the 31 links of `Build/01-wiring.csv`. On IOSv-L2 the fifth port is `Gi1/0`; on IOSv the ports are `Gi0/0`–`Gi0/7`.
4. Prepare the Linux hosts as described in `Implementation/00-lab-setup/README.md`.
5. Start nodes in batches; the full lab uses approximately 17 GiB of guest memory.

## 1. Campus Layer 2 and HSRP (Phase 2)
- Apply `Baseline/Phase2/Configurations/Phase2/Campus/<host>.cfg` to the nine switches, then `IPv6-FHRP/<host>.cfg` to the six gateways.
- Gate: Po1 bundled with both members; gateway 1 is STP root for all user VLANs; HSRP active on gateway 1 and standby on gateway 2 for every IPv4 and IPv6 group; hosts reach the virtual gateway.

## 2. Underlay (Phase 3)
- Apply `Baseline/Phase3/Configurations/Phase3/Underlay/` to the six gateways and three edge routers, then `Tracking/` and `Tracking-IPv6/` to the gateways.
- Gate: each edge has two FULL adjacencies and each gateway one, for OSPFv2 and OSPFv3; all intra-site loopback pairs reachable from Loopback0; `10.10.47.0/24` present on HQ-EDGE1.

## 3. Central services (HQ-SVC, VLAN 80)
- Deploy the files of `Baseline/Phase2/Services/HQ-SVC/` (dnsmasq, netplan, chrony, rsyslog).
- Gate: an HQ client obtains a lease in `.100–.199` with router `.1` and DNS `10.10.47.10`; `dig @10.10.47.10 svc.tvi.test` returns `10.10.47.10`.

## 4. WAN, security (Phase 4)
1. **Transport** — apply `CLI-Reference/04a-transport` to ISP1, ISP2 and the three edges. Gate: seven transport sessions Established; providers hold only public transport prefixes.
2. **IPsec** — substitute a distinct pre-shared key for each tunnel in `04b-ipsec-SUBSTITUTE-PSK` locally (never committed), apply on both ends, then `04c-enable-tunnels`. Gate: four IKEv2 SAs `READY`, inner IPv4/IPv6 pings succeed, encapsulation counters increase, captures on the provider links show ESP only.
3. **Overlay** — apply `04d-overlay-BGP`, then `04e-redistribution`. Gate: eight overlay sessions (four tunnels × two address families); remote VLAN prefixes present as OSPF external type-1 routes at every gateway; branch clients obtain DHCP leases across the WAN.
4. **NAT** — apply `04f-nat`. Gate: clients reach INET-PC with translated source addresses; inter-site traffic is not translated; Internet access continues through ISP2 when the local ISP1 link fails.
5. **Access control** — apply `04g-guest-iot-ACL` to both gateways of each site. Gate: Guest and IoT allow/deny matrix as specified in `Implementation/05-phase4c-nat-security/README.md`.
6. **Layer 2 security** — apply `04h-snooping` to the access switches, let the clients renew their leases, verify the bindings, then apply `04i-DAI-after-bindings`. Gate: valid clients unaffected; ARP with an unbound source and DHCP server messages from client ports are dropped.

## 5. Quality of service (Phase 5)
- Move the two measurement hosts to VLAN 60, renew their leases, substitute the leases into `CLI-Reference/05-qos-SUBSTITUTE-LEASES` and apply it, followed by `Implementation/06-phase5-qos/lab-scaled-policy.cfg`.
- Run `Implementation/tools/qos_probe_run.sh` (scenarios A, B, C, three runs each). Gate: no drops on the access-layer uplink; EF traffic protected under congestion.

## 6. Automation (Phase 5)
- Apply `Implementation/07-phase5-automation/bootstrap-ssh.cfg` (secret substituted locally) to the twelve managed devices and `CLI-Reference/05-management-REVIEW` to HQ-ASW1 and the three edges.
- Prepare HQ-AUTO (Netmiko, package under `/opt/tvi/Phase5`), enrol host keys with `Implementation/tools/verify_hostkeys.py`, then run `backup`, `apply`, a second `apply` and `validate` as documented in `Implementation/07-phase5-automation/README.md`.
- Gate: all targets reachable over SSH; before/after snapshots and log written; second run reports `changed=False`; NTP synchronised and syslog received on HQ-SVC.

## 7. Integration
- Run the end-to-end matrix of `Implementation/08-final-e2e/` and save the configuration of every device (`write memory`).
- Export sanitised startup configurations to `Configurations/`.
