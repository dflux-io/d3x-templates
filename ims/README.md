# IMS flows

SIP flows for IMS registration (3GPP TS 24.229, TS 33.203): Runik as the UE in
front of a P-CSCF, Runik as the S-CSCF that authenticates it, and the fuzz
driver for a P-CSCF's REGISTER parser.

## Requirements

- `rk` v0.3.0 or later, the first release with SIP.
- The UE flows run without a licence. The S-CSCF flows answer inbound traffic
  (licence feature `server.mode`) and `fuzz_sip_register` is a fuzz driver;
  both need a Pro or Enterprise licence, or a trial.

Without one, `rk` stops before the run with exit code 5 and names the
feature it needs.

## Registration pairs

Each UE flow has a far end that plays the S-CSCF. Run the UE side against a
real P-CSCF, or the S-CSCF side behind a real P-CSCF, or both against each
other with no core.

| Case | UE flow (`nf: ue`) | S-CSCF flow (`nf: scscf`) | Exchange |
|---|---|---|---|
| IMS AKA | `ims_ue_register_aka` | `ims_scscf_register_aka` | REGISTER → 401 (AKAv1-MD5) → REGISTER with RES → 200 with Service-Route, P-Associated-URI, Path echoed |
| Wrong RES | `ims_ue_register_aka_wrong_res` | `ims_scscf_register_aka_wrong_res` | REGISTER → 401 → REGISTER with a wrong RES → 403 |
| Resynchronisation | `ims_ue_register_aka_resync` | `ims_scscf_register_aka_resync` | REGISTER → 401 → REGISTER with AUTS → 401 with a new vector → REGISTER with RES → 200 |
| De-registration | `ims_ue_deregister` | `ims_scscf_deregister` | IMS AKA registration, then REGISTER with Expires: 0 → 200 |
| Digest | `ims_ue_register_digest` | `ims_scscf_register_digest` | REGISTER → 401 (MD5, qop auth) → REGISTER with the digest response → 200 |

Every flow claims one terminal state and asserts it in `final_checks`; the
other final states name what else the far end did (registered a UE it never
challenged, accepted a wrong RES, never asked for a resynchronisation).
`ims_scscf_register_aka` also resynchronises when the UE sends AUTS, so a UE
whose SQN is ahead still registers; `ims_scscf_register_aka_resync` is the one
that requires it.

AKA runs Milenage with the subscriber's K and OPc on both sides, and the
S-CSCF starts its SQN from the subscriber's `sqn`. Digest uses the
subscriber's `sip_password`. The S-CSCF finds the subscriber by the IMPI in
the REGISTER's Authorization; by default the IMPI is
`<IMSI>@ims.mnc<MNC>.mcc<MCC>.3gppnetwork.org` (TS 23.003 §13.3), and a
subscriber may set its own `impi` and `impu`.

## IMS AKA without IPsec

Runik does not set up the IPsec security associations of TS 33.203: the
REGISTER that answers the challenge goes out unprotected, like the first one.
Run the IMS AKA UE flows (`ims_ue_register_aka`, its `_wrong_res` and `_resync`
variants, and `ims_ue_deregister`) against a network that accepts IMS AKA
without IPsec.

An S-CSCF that requires the protected REGISTER takes the second one for a new
registration and challenges it again with 401 (TS 24.229 §5.4.1.2.1). That is
correct behaviour, and these flows fail against it. For
`ims_ue_register_aka_wrong_res` it ends in `challenged_again`: the 403 the flow
claims is what TS 24.229 §5.4.1.2.3A requires for a protected REGISTER with a
wrong answer.

The digest flows do not depend on IPsec.

## Runik vs Runik

The two ends are two rk processes, each with its own env. The UE's SIP peer
is the S-CSCF's listener. An env for the UE:

```yaml
nfs:
  - { name: ue-1, role: ue, transport: gm }
transports:
  gm:
    protocol: sip
    sip:
      local: { domain: ims.mnc001.mcc001.3gppnetwork.org }
      listeners:
        - { transport: udp, addr: 127.0.0.1, port: 5070 }
      peers:
        - { name: pcscf, transport: udp, addr: 127.0.0.1, port: 5060 }
```

and for the S-CSCF:

```yaml
nfs:
  - { name: scscf-1, role: scscf, transport: mw }
transports:
  mw:
    protocol: sip
    sip:
      local: { domain: ims.mnc001.mcc001.3gppnetwork.org }
      listeners:
        - { transport: udp, addr: 127.0.0.1, port: 5060 }
```

Both read the same subscribers:

```yaml
config:
  mcc: "001"
  mnc: "01"
subscribers:
  - supi: "imsi-001-01-0000000001"
    key: "465B5CE8B199B49FAA5F0A2EE238A6BC"
    opc: "CD63CB71954A9F4E48A5994E37A02BAF"
    sqn: "000000000000"
    sip_password: "secret"
```

Start the S-CSCF first; it serves the run's repetitions:

```bash
rk run-flow -flow ims_scscf_register_aka -templates . -c scscf.yaml -s subscribers.yaml &
rk run-flow -flow ims_ue_register_aka -templates . -c ue.yaml -s subscribers.yaml
```

Each side's exit code is its own verdict.

## Fuzzing a P-CSCF

`fuzz_sip_register` is a structure-aware fuzz driver: it mutates an initial
REGISTER, which a P-CSCF parses from any UE before there is a security
association, and waits for an answer. `sip_register_known_good` is its
known-good replay, a clean REGISTER the P-CSCF must keep answering. Use the
UE env above with the peer set to the P-CSCF under test:

```bash
rk run-flow -flow fuzz_sip_register -templates . -c ue.yaml \
    -gen-subscriber -fuzz-known-good sip_register_known_good
```
