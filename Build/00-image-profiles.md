# Image profiles — Compact lab

| Image family | EVE-NG image folder | Software version | Nodes | RAM per node |
|---|---|---|---:|---:|
| Cisco IOSv-L2 | `viosl2-152` | IOS vios_l2 15.2 (Experimental, 2020-09-24) | 9 | 1024 MiB |
| Cisco IOSv | `vios-159` | IOSv 15.9(3)M6 | 5 | 1024 MiB |
| Linux | `linux-ubuntu-2204` | Ubuntu Server 22.04.5 LTS | 6 | 512 MiB |

The six Linux nodes (HQ-SVC, HQ-AUTO, HQ-PC, HN-PC, DN-PC, INET-PC) share one base disk; each node keeps its own copy-on-write overlay. Total guest memory is approximately 17 GiB. Images are licensed material and are not stored in this repository.
