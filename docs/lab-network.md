# Lab network

Author: Ahmed Ehab. Every scenario capture comes from this network, so what happened in a capture is known exactly.

## Diagram

```
VMware vmnet2: host-only, 10.10.10.0/24, DHCP off, no NAT, no gateway

  lab-victim            lab-server                    lab-attacker
  10.10.10.10           10.10.10.20                   10.10.10.30
  the "user" machine    nginx, SSH, dnsmasq           Kali, from week 6
       |                     |  <- captures here           |
       +---------------------+-----------------------------+
                             |
                        10.10.10.1  VMware host adapter, only used to copy files out

Not connected to vmnet2: the week-1 Ubuntu VM that both machines were cloned from
```

## Machines

| VM | OS | RAM | Disk | IP | Role |
|---|---|---|---|---|---|
| `lab-victim` | Ubuntu 24.04 Desktop | 4 GB | 50 GB | 10.10.10.10 | Browses, downloads, logs in. A Windows victim comes later |
| `lab-server` | Ubuntu 24.04 Desktop | 4 GB | 50 GB | 10.10.10.20 | Web, file, SSH and DNS server; records the captures |
| `lab-attacker` | Kali Linux | to decide | to decide | 10.10.10.30 | Attacks, from week 6. Not connected yet |

Both Ubuntu machines are full clones of the week-1 VM. `lab-server` therefore runs Desktop instead of the planned Server edition, and already has Zeek and Suricata. The user on both is `ahmed`; `lab-victim` logs in to `lab-server` with an SSH key.

`www.lab.test` and `files.lab.test` both point to 10.10.10.20. dnsmasq on `lab-server` answers for them and forwards nothing.

## How internet access is cut

- vmnet2 is host-only, so VMware does not route it to the internet or the home network.
- The VMs have no default gateway. `ping 8.8.8.8` must fail.
- DNS only knows `*.lab.test`.
- Packages are installed while the VM is still on NAT. After the switch to vmnet2, the VM has no other adapter.

**One path remains:** the VMware host is on vmnet2 as 10.10.10.1, which lets us copy captures out. Before any attack scenario (week 6), untick "Connect a host virtual adapter to this network" in the Virtual Network Editor while the scenario runs.

## Where captures are taken

On `lab-server`, with `lab/scripts/capture.sh`. Two settings matter:

- **Offloading is turned off first.** A packet is recorded before the network card fills in its checksum. Capturing on the receiving side fixes this for packets that arrive at `lab-server`, but not for the replies it sends. Those would still raise "invalid checksum" alerts.
- **Traffic of 10.10.10.1 is left out**, because Windows broadcasts are not part of a scenario.

## Background traffic

Ubuntu Desktop talks to the network on its own: connectivity checks, snap, location, mDNS and time sync. In a first test this made 880 packets for a scenario that needs about 30. `lab/scripts/quiet-background.sh` turns these services off, and both setup scripts run it.

Time sync is off too, so the clocks can drift apart. On 31 December 2026 the clock of `lab-server` was about 0.74 seconds behind `lab-victim`. Compare step times with packet times with that in mind.

## Snapshots

| VM | Snapshot | State |
|---|---|---|
| `lab-victim` | `clean-2026-12-31` | Packages installed, background traffic off, on vmnet2, `setup-victim.sh check` passes |
| `lab-server` | `clean-2026-12-31` | Packages installed, background traffic off, on vmnet2, nginx, SSH and dnsmasq running |

Go back to the clean snapshot before each new scenario.

## Build it again

1. VMware **Virtual Network Editor**: add VMnet2, host-only, subnet 10.10.10.0, mask 255.255.255.0, DHCP off.
2. With each VM on **NAT**, copy `lab/scripts/` to it and install:
   `sudo ./setup-server.sh install` on `lab-server`, `sudo ./setup-victim.sh install` on `lab-victim`.
3. Move both adapters to **Custom: VMnet2**. Find the interface name with `ip -br link`, then:
   `sudo ./setup-server.sh network ens33`, `sudo ./setup-victim.sh network ens33`.
4. On `lab-victim`: `./setup-victim.sh check`. All five lines must say OK.
5. On `lab-victim`: `ssh-keygen -t ed25519`, then `ssh-copy-id ahmed@10.10.10.20`. The SSH scenario needs it.
6. Take the snapshots.

## Record a scenario

| Step | Where | Command |
|---|---|---|
| 1 | `lab-server` | `sudo ./capture.sh ens33 benign-01` |
| 2 | `lab-victim` | `./benign-traffic.sh benign-01` |
| 3 | `lab-server` | Ctrl+C |
| 4 | `lab-server` | `./analyze.sh benign-01.pcap` |
| 5 | `lab-server` | `python3 make_manifest.py benign-01.pcap --purpose "Web browsing" --drive-link <link>` |

Before step 4, copy `<name>-steps.tsv` from `lab-victim` to the same folder. Community ID must be on in `suricata.yaml`; `analyze.sh` checks this.

The PCAP goes to the team Drive, in *PCAPs (lab captures)*. Only the manifest goes to Git, in `lab/benign/`.
