# HQ-SVC — central services configuration

Configuration deployed on HQ-SVC (Ubuntu Server 22.04.5, interface `ens3`, `10.10.47.10/24`, VLAN 80) in the lab `TVI-Compact-20`. The general procedure is described in [`../setup.md`](../setup.md).

| File in this folder | Location on HQ-SVC | Purpose |
|---|---|---|
| `dnsmasq-tvi.conf` | `/etc/dnsmasq.d/tvi.conf` | 13 DHCP scopes (relayed from all sites) and the authoritative zone `tvi.test` |
| `dnsmasq-override.conf` | `/etc/systemd/system/dnsmasq.service.d/override.conf` | Starts dnsmasq after `network-online.target` |
| `netplan-99-tvi.yaml` | `/etc/netplan/99-tvi.yaml` | Static addressing: `10.10.47.10/24`, `2001:db8:10:50::10/64`, gateway `10.10.47.1` (HSRP VIP of VLAN 80) |
| `chrony-tvi.conf` | `/etc/chrony/conf.d/tvi.conf` | NTP server for the lab (`local stratum 8`, clients `10.0.0.0/8`) |
| `rsyslog-tvi-remote.conf` | `/etc/rsyslog.d/10-tvi-remote.conf` | Syslog collector on UDP 514; one file per source in `/var/log/tvi-network/` |

## dnsmasq settings
- `interface=ens3` with `bind-dynamic`: dnsmasq listens on `ens3` only and starts even if the interface is configured after the service.
- `no-resolv`, `local=/tvi.test/`, `host-record=svc.tvi.test,10.10.47.10`: authoritative for the lab zone without upstream resolution.
- One `dhcp-range` per user VLAN (`.100–.199`, 12 h) with per-scope options for router (`.1`), DNS (`10.10.47.10`) and domain (`tvi.test`). dnsmasq selects the scope from the relay address (`giaddr`) of each request.

## Deployment
HQ-SVC has no Internet access (it is attached only to L34). Packages and files were installed into the node's disk overlay from the EVE-NG host while the node was stopped:

```bash
virt-customize -a /opt/unetlab/tmp/0/<lab-id>/<node-id>/virtioa.qcow2 --network \
  --install dnsmasq,chrony \
  --mkdir /etc/systemd/system/dnsmasq.service.d \
  --upload dnsmasq-override.conf:/etc/systemd/system/dnsmasq.service.d/override.conf \
  --upload dnsmasq-tvi.conf:/etc/dnsmasq.d/tvi.conf \
  --upload chrony-tvi.conf:/etc/chrony/conf.d/tvi.conf \
  --upload rsyslog-tvi-remote.conf:/etc/rsyslog.d/10-tvi-remote.conf \
  --run-command "dnsmasq --test --conf-file=/etc/dnsmasq.d/tvi.conf" \
  --run-command "systemctl enable dnsmasq chrony rsyslog"
```

## Verification
- DNS over UDP and TCP: `dig @10.10.47.10 svc.tvi.test A +short` returns `10.10.47.10`; names outside `tvi.test` are refused.
- DHCP through the relay at all three sites: leases `10.10.0.169` (HQ), `10.20.0.168` (HN), `10.30.0.167` (DN) with router `.1` and DNS `10.10.47.10` — see `Implementation/02-phase3-underlay/` and `Implementation/04-phase4b-ipsec-overlay/`.
- Services listening: UDP 53, 67, 123, 514; NTP stratum 8; syslog received from the network devices (`Implementation/07-phase5-automation/`).

Operational commands on the node:
```bash
systemctl status dnsmasq chrony rsyslog --no-pager
sudo ss -lunp | grep -E ':(53|67|123|514) '
cat /var/lib/misc/dnsmasq.leases
ls /var/log/tvi-network/
```
