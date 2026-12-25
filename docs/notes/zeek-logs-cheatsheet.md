# Zeek log cheat sheet (week 1)

Author: Ahmed Ehab. Every example value comes from `lab/samples/week1/zeek/`, made with Zeek 9.0.2.

| Log | One line means | Main ID |
|---|---|---|
| `conn.log` | one connection (TCP, UDP or ICMP) | `uid` |
| `dns.log` | one DNS query and its answer | `uid` |
| `http.log` | one HTTP request and its response | `uid`, `resp_fuids` |
| `files.log` | one file seen inside a connection | `fuid`, `uid` |
| `ssl.log` | one TLS connection | `uid` |

**Fields in all five logs**

- `ts`: time in seconds since 1970, UTC. `1798198420.528823` is 2026-12-25 11:33:40 UTC (13:33:40 in Cairo).
- `id.orig_h`, `id.orig_p`: IP and port of the side that started the connection.
- `id.resp_h`, `id.resp_p`: IP and port of the side that answered.

In JSON these names contain a dot, so jq needs quotes: `."id.orig_h"`.

## conn.log

Example: the HTTP connection to example.com.

| Field | Meaning | Example |
|---|---|---|
| `uid` | Unique ID of the connection, repeated in the other logs | `C2PxZP3Z8J2szqRj4b` |
| `id.resp_h` | Server IP | `172.66.147.243` |
| `id.resp_p` | Server port | `80` |
| `proto` | Transport protocol | `tcp` |
| `service` | Application protocol Zeek recognised; missing if none | `http` |
| `duration` | Length in seconds | `0.148` |
| `orig_bytes` | Payload bytes sent by the client | `74` |
| `resp_bytes` | Payload bytes sent by the server | `936` |
| `conn_state` | How the connection went | `SF` |
| `history` | Order of events; uppercase = client, lowercase = server | `ShADadFf` |

**conn_state values**

| Value | Meaning | In my logs |
|---|---|---|
| `SF` | Opened and closed normally. For UDP: traffic seen both ways | Most connections |
| `S0` | Client tried to connect, no reply | `10.255.255.1:80` |
| `REJ` | Client tried to connect, server refused | None |

**history letters:** `S` SYN, `H` SYN-ACK, `A` ACK, `D` data, `F` FIN, `R` reset.

## dns.log

Example: the A lookup for example.com.

| Field | Meaning | Example |
|---|---|---|
| `uid` | ID of the DNS connection | `C7SKelZBibGYFevBf` |
| `id.resp_h` | DNS server asked | `192.168.152.2` |
| `trans_id` | DNS transaction ID, matches a reply to its query | `64414` |
| `query` | Name looked up | `example.com` |
| `qtype_name` | Record type: `A` = IPv4, `AAAA` = IPv6 | `A` |
| `rcode_name` | Result: `NOERROR` = success, `NXDOMAIN` = name does not exist | `NOERROR` |
| `answers` | Records returned | `172.66.147.243`, `104.20.23.154` |
| `TTLs` | Seconds each answer may be cached | `5.0`, `5.0` |
| `rtt` | Seconds between query and reply | `0.0159` |

## http.log

Example: the request to example.com.

| Field | Meaning | Example |
|---|---|---|
| `uid` | Same value as in `conn.log` | `C2PxZP3Z8J2szqRj4b` |
| `method` | Request type | `GET` |
| `host` | Site requested (Host header) | `example.com` |
| `uri` | Path requested | `/` |
| `user_agent` | Program that made the request; can be faked | `curl/8.5.0` |
| `status_code` | Server's result code | `200` |
| `response_body_len` | Size of the response body in bytes | `577` |
| `resp_fuids` | IDs of the files in the response | `FRTdR93ha8VyDGihj3` |
| `resp_mime_types` | Types of those files | `text/html` |

## files.log

Example: the page returned by example.com.

| Field | Meaning | Example |
|---|---|---|
| `fuid` | Unique ID of the file | `FRTdR93ha8VyDGihj3` |
| `uid` | Connection that carried it | `C2PxZP3Z8J2szqRj4b` |
| `source` | Protocol it came from | `HTTP` |
| `mime_type` | File type, detected from the content | `text/html` |
| `seen_bytes` | Bytes Zeek saw | `577` |
| `missing_bytes` | Bytes lost; above 0 means an incomplete file | `0` |
| `sha256` | Hash of the content, used to look the file up in threat intel | `25ddf2c883e0d1958ea971d279a7e4f0fd446724ee3db7db19dadabd4a62e484` |

The hashes are there because we load `frameworks/files/hash-all-files`.

## ssl.log

Example: the HTTPS connection to example.org.

| Field | Meaning | Example |
|---|---|---|
| `uid` | Same value as in `conn.log` | `CmzYkZ3s19154BrZ7` |
| `server_name` | Site the client asked for (SNI) | `example.org` |
| `version` | TLS version | `TLSv13` |
| `cipher` | Encryption used | `TLS_AES_256_GCM_SHA384` |
| `curve` | Key exchange curve | `x25519` |
| `resumed` | Whether an earlier session was reused | `false` |
| `established` | Whether the TLS handshake succeeded | `true` |

## How the logs link together

| From | To | Link | Type |
|---|---|---|---|
| `http.log`, `ssl.log`, `dns.log` | `conn.log` | same `uid` | Exact |
| `http.log` | `files.log` | `resp_fuids` = `fuid` | Exact |
| `dns.log` | later connection in `conn.log` | IP in `answers` = `id.resp_h`, close in time | **Inferred** |

### Exercise answers

**1. HTTP request to its connection.**
The `uid` is `C2PxZP3Z8J2szqRj4b` in both logs. Ports: 33368 (client) to 80 (server). Bytes: 74 sent, 936 received. State: `SF`. The 936 bytes are the 577-byte page plus 359 bytes of HTTP headers.

**2. HTTP request to its file.**
`resp_fuids` is `FRTdR93ha8VyDGihj3`, which is the `fuid` in `files.log`. MIME type: `text/html`. SHA-256: `25ddf2c883e0d1958ea971d279a7e4f0fd446724ee3db7db19dadabd4a62e484`.

**3. DNS lookup to the HTTP connection.**
The uids differ (`C7SKelZBibGYFevBf` and `C2PxZP3Z8J2szqRj4b`) because these are two separate connections: UDP to the DNS server `192.168.152.2:53`, then TCP to the web server `172.66.147.243:80`. We link them by IP and time: the DNS answer contains `172.66.147.243`, and the connection to that IP starts about 36 ms after the answer arrives. The link is **inferred** because Zeek does not record it. It could be wrong, for example when several sites share one IP.

**4. HTTPS to example.org** (`uid` `CmzYkZ3s19154BrZ7`).
- Visible: IPs, ports, time, duration, sizes (797 bytes sent, 5411 received), server name, TLS version and cipher.
- Not visible: URI, method, headers, status code, page content and its hash. With TLS 1.3 the server certificate is encrypted too.

**5. A connection that is not SF** (`uid` `CNGGXM1OuujvX6dLW6`).
The connection to `10.255.255.1:80` has state `S0`. Its history is `S`, with 5 packets sent and 0 received: the client repeated its SYN and nobody replied. One S0 can be a host that is down or a firewall dropping packets. Many S0 lines from one source can mean a port scan.

### One connection I did not create

`C6qHQV3AxbaWn374z5` goes to `104.18.43.178:443`. Its history, `DFafA`, has no `S`, so it was opened before the capture started and we only see its end. That is why `service` is missing. It is probably background traffic from the VM.
