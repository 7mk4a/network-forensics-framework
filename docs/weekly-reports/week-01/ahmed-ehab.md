# Week 1 report: Ahmed Ehab

Dates: 18-24 Dec 2026 (lab work done on 25 Dec)

## 1. Planned tasks (copy from my guide)

- Prepare a Linux environment with Docker
- Install Wireshark and tshark, and make my own lab capture
- Run Zeek on the capture with JSON output
- Study conn, dns, http, files and ssl logs, do the linking exercise, write the cheat sheet
- Install Suricata, run it on the capture, read the alert
- Clone the repo, run the Docker stack, open a pull request

## 2. What I finished

- Ubuntu 24.04 VM in VMware with Docker -> my machine
- Lab capture with DNS, HTTP, HTTPS and the test alert -> TODO: Drive link
- Zeek logs -> `lab/samples/week1/zeek/`
- Suricata alerts -> `lab/samples/week1/alerts.json`
- Sample README -> `lab/samples/week1/README.md`
- Cheat sheet with exercise answers -> `docs/notes/zeek-logs-cheatsheet.md`
- Pull request -> TODO: link

## 3. Deliverables checklist (done / partly / not done, with reason)

| Deliverable | Status |
|---|---|
| Wireshark/tshark, Zeek and Suricata working | Done |
| Own lab capture, shared outside Git | Done |
| Zeek JSON logs | Done |
| Suricata alerts | Done |
| Sample README | Done |
| Zeek cheat sheet | Done |
| Pull request opened and reviewed | TODO |
| Docker stack running (`/health` returns ok) | TODO |
| Weekly report + voice note | TODO: voice note |

## 4. Problems I hit and how I solved them

- **testmynids.org did not return the test text**, so Suricata could not alert. I served the same text from a local nginx container and captured again.
- **Container traffic is not on ens33.** I captured `docker0` as well and merged the two files with `mergecap`.
- **`sudo kill %1` in the guide does not work**, because sudo does not know the shell's job numbers. I used `sudo pkill tcpdump`.
- **41 "invalid checksum" alerts in Suricata.** They are noise from capturing on the sending machine, not attacks.

## 5. What still blocks me (and who can help)



## 6. What I learned (bullets, in my own words)

suricata alerts and reads the logs

## 7. Hours spent per day

5

## 8. Plan for next week



## 9. Questions for the team


