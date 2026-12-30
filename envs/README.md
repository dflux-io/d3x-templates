# Environments

An environment is the file `rk` takes with `-c`: what `rk` plays, and where the
network function under test is. These are complete files to start from. Every
address is a loopback or an example, so the two ends of a pair run against each
other as they are. For your own network, copy a file outside this repository and
change the lines marked `CHANGE`.

```sh
rk lint -c envs/smf-pfcp.yaml -flow smf_pfcp_association_setup -templates .
rk check -c envs/smf-pfcp.yaml
```

The first command checks the file, and that it has what the flow needs. The second
tries to reach the peer. What each key means:
[The environment](https://docs.dflux.io/runik/latest/concepts/environment).

## One thing `rk` can be

These are what `rk init env` writes, which has more of them.

| File | `rk` is | For | Its other end |
|---|---|---|---|
| `gnb-ngap.yaml` | a gNB and its UEs | `gnb/`, the `gnb_*`, `gnb-*` and `pentest-n2` suites | `amf-ngap.yaml` |
| `amf-ngap.yaml` | an AMF | `amf/` | `gnb-ngap.yaml` |
| `mme-diameter.yaml` | an MME on S6a | `diameter/s6a/` | `hss-diameter.yaml` |
| `hss-diameter.yaml` | an HSS on S6a | the `hss_*` flows of `diameter/s6a/` | `mme-diameter.yaml` |
| `pgw-diameter.yaml` | a PGW on Gx | `diameter/gx/` | `pcrf-diameter.yaml` |
| `pcrf-diameter.yaml` | a PCRF, on Gx and Rx | the `pcrf_*` flows of `diameter/gx/` | `pgw-diameter.yaml` |
| `af-diameter.yaml` | an AF on Rx | `diameter/rx/` | `pcrf-diameter.yaml` |
| `smf-pfcp.yaml` | an SMF on N4 that dials | `smf/pfcp_*`, `pfcp/`, the suites `upf_n4*`, `upf_smoke`, `upf-*`, `pfcp_load_steps` and `pentest-n4` | `upf-pfcp.yaml` |
| `upf-pfcp.yaml` | a UPF on N4 that listens | `upf/pfcp_*` | `smf-pfcp.yaml` |
| `gnb-gtpu.yaml` | an SMF on N4 and a gNB on N3 | the suite `upf_dut`: a UPF with traffic | a real UPF |
| `ue-sip.yaml` | IMS UEs | the `ue_*` flows of `ims/`, SIP fuzzing | `scscf-sip.yaml` |
| `scscf-sip.yaml` | an S-CSCF | the `scscf_*` flows of `ims/` | `ue-sip.yaml` |
| `ausf-sbi.yaml`, `bsf-sbi.yaml`, `chf-sbi.yaml`, `nrf-sbi.yaml`, `nssf-sbi.yaml`, `pcf-sbi.yaml`, `smf-sbi.yaml`, `udm-sbi.yaml`, `udr-sbi.yaml` | a consumer of that NF | the flows with that `nf:` and `protocol: sbi` | |
| `ausf-sbi-server.yaml`, `udm-sbi-server.yaml` | an AUSF, a UDM | the `*_server` flows of `sbi/` | `peers-sbi.yaml` |
| `udm-sbi-server.yaml` | a UDM | `udm_amf_registration_ue_ambr_server` | `udm-sbi.yaml` |
| `nrf-sbi-server.yaml` | an NRF | `nrf_nfm_instance_server` | `nrf-sbi.yaml`, with the suite `nrf_instance_steps` |
| `external-rest.yaml` | an HTTP client | `rest/scp_admin_client.yaml` | `external-rest-server.yaml` |
| `external-rest-http1.yaml` | an HTTP/1.1 client with a bearer token | `rest_subscriber_provisioning`: an API that does not speak HTTP/2 | `external-rest-server.yaml` |
| `external-rest-server.yaml` | an HTTP server | the `*_receiver` flows of `namf/`, `nrf/` and `pcf/`, the `*_server` flows of `rest/` | `external-rest.yaml` |

## For the flows of this repository

| File | `rk` is | For |
|---|---|---|
| `core-sbi.yaml` | a consumer of nine NFs | the suites `ausf-*`, `bsf-*`, `chf-*`, `nssf-*`, `nudr-*`, `pcf-*`, `signature-*` and `udm-*` |
| `udm-sbi-oauth2.yaml` | an AMF that calls a UDM with an OAuth2 token of the NRF | the flows of `udm/` that call only the UDM; `scope` is for the `sdm_*` ones as it is |
| `smf-sbi-pfcp.yaml` | a consumer of an SMF, and an SMF on N4 | the suites `smf-*` |
| `nrf-rest.yaml` | a client of an NRF | `nrf/` and its suites |
| `metrics-rest.yaml` | a Prometheus client, and an SMF on N4 | the `upf_metrics_*` flows of `rest/`, the suite `upf_metrics` |
| `two-gnbs-ngap.yaml` | two gNBs on one AMF | the handover flows |
| `amf-reflector-ngap.yaml` | an AMF, and a UPF that sends all traffic back | the `gnb/` flows with user-plane traffic, against the `rk` of `gnb-ngap.yaml` |
| `two-amfs-ngap.yaml` | two gNBs, each on its own AMF | the suite `gnb-inter-amf` |
| `peers-sbi.yaml` | the consumer of the pairs of `sbi/` | `rk` against `rk` |
| `udm-loopback-sbi.yaml` | a UDM and its consumer, both | the suite `sbi_load_baseline` |
| `smf-dials-pfcp.yaml` | an SMF and a UPF, both | the suite `pfcp_loopback_smf_dials` |
| `upf-dials-pfcp.yaml` | a UPF and an SMF, both | the suite `pfcp_loopback_upf_dials` |
| `two-upfs-pfcp.yaml` | an SMF and two UPFs, all of them | the suite `pfcp_two_upfs` |

`subscribers.yaml` goes with `-s`. The keys are examples: a core knows only the
subscribers that were provisioned in it.

## Flows that need more

- **A second identity of `rk`**, which only your network can give it: the flows
  that send to `ausf_udm`, `smf_amf_b` or `udm_smf_b`,
  and the suite `pentest-sbi`, which runs them. See `core-sbi.yaml`.
- **Certificates**: the TLS flows of `nrf/`. See `nrf/README.md`.
- **The Namf subscriptions** of `namf/`: `external-rest.yaml` with the NF named
  `amf`, and `http1: true` when the AMF speaks HTTP/1.1.
- **`multinf_ngap_plus_diameter`**: `gnb-ngap.yaml` with the NF and the transport
  of `mme-diameter.yaml` added.

On a host without SCTP, change `transport: sctp` to `tcp` in the Diameter files, on
both ends. NGAP has no other transport: run it on Linux.
