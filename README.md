<p align="center">
  <img src="d3x-mark.png" alt="d3x" width="80" height="80">
</p>

# d3x-templates

Declarative YAML flows and suites for **dflux Runik** (`rk`).

This repository is the **corpus**, not the engine. Each file is a state machine Runik drives against a real 5G core. Runik binary is separate and proprietary; these templates are Apache-2.0 so you can read them, copy them, and write your own.

A flow succeeded **if and only if** Runik says so: the FSM reached a state the template names as its correct outcome, **and** the end-of-flow assertions (`final_checks`) confirm the right messages were sent and received. Gate on `rk run-flow`'s exit code (0 pass, 1 fail, 3 unsupported). `all_passed` alone is not that answer.

## Quick start

```bash
git clone https://github.com/dflux-io/d3x-templates.git
# Install rk: https://docs.dflux.io/runik/latest/get-started/install

rk lint -templates ./d3x-templates

cp d3x-templates/envs/gnb-ngap.yaml lab.yaml
cp d3x-templates/envs/subscribers.yaml .
# Change the lines marked CHANGE in both, then:

rk run-flow \
    -flow registration \
    -templates ./d3x-templates \
    -c lab.yaml \
    -s subscribers.yaml \
    -trace
```

`lab.yaml` is your [environment](https://docs.dflux.io/runik/latest/concepts/environment) (the NFs `rk` plays and where the core is) and `subscribers.yaml` your [subscribers](https://docs.dflux.io/runik/latest/concepts/subscribers). [`envs/`](envs) has a starting environment for each thing `rk` can be, and the [quickstart](https://docs.dflux.io/runik/latest/get-started/quickstart) explains both files.

Use `rk` 0.6.0 or later, the latest release if you can. An `rk` that meets a key or a message name it does not know refuses to load this repository, whichever flow you run. `rk version` prints yours.

`-templates` is required. The loader walks the directory, picks up every `kind: flow` and `kind: suite` YAML, and resolves `-flow` / `-suite` **by the YAML `name:` field**, not by file path. It leaves out `envs/` and `fuzz/` at the top, directories whose name starts with a dot (`.github/`) and `certifications/`; point `-templates` at `certifications/<pack>` to run a pack.

```bash
rk run-suite \
    -suite gnb-compliance \
    -templates ./d3x-templates \
    -c lab.yaml \
    -s subscribers.yaml
```

`rk run-suite` needs a licence that grants the feature `suites`. Without one `rk` exits 5 and names the feature.

## Find a flow

```bash
rk catalog -templates ./d3x-templates                          # an overview
rk catalog -templates ./d3x-templates -protocol pfcp -nf smf   # filters
rk catalog -templates ./d3x-templates handover                 # words
rk describe -flow registration -templates ./d3x-templates      # one flow
```

[`catalog.json`](catalog.json) is the same index as a file. [`AGENTS.md`](AGENTS.md) is the guide for an AI agent that runs or writes flows.

## Layout

| Directory | What it drives |
|---|---|
| `gnb/` | NGAP/NAS from a gNB: registration, session, handover, paging, SMS, security, identity |
| `certifications/gnb/` | Copies of `gnb/` flows that match a row of the gNB black-box certificate. Named by path-row id. Left out when the whole repository is loaded; run a pack on its own with `-templates certifications/gnb`. |
| `amf/` | Server-mode AMF (Runik *is* the AMF) |
| `nrf/` | Nnrf NFManagement, Discovery, AccessToken, Bootstrapping, subscriptions |
| `ausf/` | Nausf UE authentication, SoR/UPU protection |
| `udm/` | Nudm SDM / UECM / UEAU |
| `smf/` | Nsmf PDU session; N4/PFCP with Runik as the SMF — association, session lifecycle, the SMF's answers to a UPF's reports, and the UPF-under-test flows (SMF on N4 + gNB on N3) |
| `upf/` | N4/PFCP with Runik as the UPF — responders, UPF-initiated association, node and session reports |
| `pcf/` | Npcf SM/UE/AM policy, policy authorization, event exposure, background data transfer |
| `nssf/` | Nnssf NS Selection / NSSAI availability |
| `bsf/` | Nbsf management |
| `chf/` | Nchf converged charging: sessions, quota and final units, notifications |
| `nudr/` | Nudr influence / provisioning |
| `namf/` | Namf communication (N1N2 transfer, status subscribe, EnableUEReachability) |
| `sbi/` | Generic SBI client/server and load |
| `pfcp/` | PFCP client/server setup and fuzz |
| `diameter/` | S6a / Gx / Rx |
| `rest/` | SCP-admin REST; a subscriber provisioning API; scrapes of a UPF's Prometheus endpoint (`upf_metrics_*`) |
| `scp/` | SCP policy (Diameter lifecycle) |
| `multinf/` | Multi-protocol (NGAP + Diameter on one UE) |
| `ims/` | SIP: IMS registration with IMS AKA and digest, Runik as the UE or the S-CSCF; P-CSCF REGISTER fuzzing |
| `suites/` | Multi-flow packs (compliance, security, smoke, load, PFCP loopback) |
| `envs/` | Environments to start from, and subscribers. `envs/README.md` says which flows each is for |
| `fuzz/` | `targets.yaml`, the targets of `rk fuzz` |
| `scripts/` | `update-catalog.sh` writes `catalog.json`; `lint-customer-text.py` checks the public text |

A PFCP flow lives in the directory of the NF Runik plays in it, and its `nf:` says the same: `smf/pfcp_*` flows have Runik as the SMF, `upf/pfcp_*` flows have Runik as the UPF. Most come in pairs — the side that sends a request and the side that answers it — and the two `suites/pfcp_loopback_*` suites run every pair with Runik on both ends of N4, no core needed:

```bash
rk run-suite -suite pfcp_loopback_smf_dials -templates . -c envs/smf-dials-pfcp.yaml
rk run-suite -suite pfcp_loopback_upf_dials -templates . -c envs/upf-dials-pfcp.yaml
```

To test a real UPF, run the `smf/pfcp_*` side against it; to test a real SMF, the `upf/pfcp_*` side.

A flow that another flow can answer names it in `peer_flow:`, so two `rk` can run the pair with no core. `rk describe` shows it from both sides.

`diameter/` holds two kinds of flow: echo flows for an SCP in echo mode, and request/answer pairs — MME↔HSS on S6a, PGW↔PCRF on Gx — that run against a real HSS/PCRF or with Runik on both ends in two rk processes. `diameter/README.md` lists the pairs and how to run them.

`ims/README.md` lists the IMS registration pairs and how to run them Runik against Runik.

`nrf/README.md` is the operational manual for the NRF suites (bring-up, JWT key, persistence / mTLS / concurrency workers).

## Flows and suites

A **flow** is one procedure: states, transitions, `send` / `check` / `extract` / `uplane_start` actions, and optional `final_checks`. A **suite** is an ordered list of flow names, with per-step workload, `stop_on_failure`, and cleanup steps.

`final_checks` is where a flow **states a claim**. Without it Runik can only say that no check failed — including a flow that never reached a terminal. Most `gnb/` flows carry them; that is what v1 coverage asserts. A core not supporting a scenario is a fine and expected result: it is the answer, not a failure of the template.

## Authoring

1. Copy the closest existing flow.
2. Give it a unique `name:` (the catalog is name-keyed; duplicates fail load).
3. Put `final_checks` on anything you want Runik to verdict. An assertion never shown to fail is not evidence — prove a new check discriminates.
4. `rk lint -templates .` must accept the whole tree. One bad YAML aborts the catalog. CI runs it, and on each `certifications/<pack>` (`.github/workflows/lint.yml`).
5. Run `scripts/update-catalog.sh` and commit `catalog.json` with the flow.
6. `description:` and `detail:` are what a user reads in Runik Control: say what the flow does and what it checks, with the 3GPP clause.
7. Comments are public too. A comment says what the flow sends, what the clause requires, and which outcomes the assertions accept and why. Leave out requirement and ticket ids, issue numbers, files and paths of a private source tree, lab hosts and results, dates, to-do notes and plan phases, and do not name a third-party core.
8. `scripts/lint-customer-text.py` (needs PyYAML; run in CI) checks steps 6 and 7, and fails on an unquoted `description:` or `detail:` that a ` #` cuts short.

Do not put scoring, classification, or “did it really pass?” logic outside the Runik. If the verdict needs a fact, put the assertion in the template.

## Compatibility

These templates were authored against one core and run against others as well. A flow Runik cannot encode, or cannot decode a real core’s reply for, is a **Runik** bug, not a template caveat.

## License

Apache License 2.0. See [LICENSE](LICENSE).
