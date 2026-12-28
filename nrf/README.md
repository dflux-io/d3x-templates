# NRF Flows: How to Run

This directory contains rk flows that test an NRF over REST/HTTP-2
against TS 29.510.

Suites are organised **by Nnrf service** (matching TS 29.510):

**Run via `run-suite`:**

- **`nrf_smoke`**: one happy-path flow per service (6 flows).
- **`nrf_nfm`**: Nnrf_NFManagement depth + negatives (14 flows).
- **`nrf_oauth`**: Nnrf_AccessToken depth (7 flows).
- **`nrf_bstr`**: Nnrf_Bootstrapping (2 flows).
- **`nrf_disc`**: Nnrf_NFDiscovery filters + negatives (10 flows).
- **`nrf_sub`**: NFM Subscriptions CRUD and subscription conditions (7 flows).
- **`nrf_problem`**: RFC 7807 ProblemDetails shape (1 flow).
- **`nrf_instance_steps`**: one NF instance over three steps that share its id (3 flows).

**Run with their own setup (not `run-suite`; see "Flows that need their own setup" below):**

- Persistence / restart survival (`persistence_*`).
- Heartbeat timeouts and token expiry (`heartbeat_*`, `oauth_token_expired`).
- TLS / mutual-TLS handshake (`tls_handshake_*`, `mtls_*`).
- Subscription notification round-trip (`notify_receiver`).
- OAuth2 enforcement (`oauth_required_mode`, `bstr_oauth_required_still_public`).
- Concurrent-request burst, N=100 (`conc_*`).

The suite table below is the inventory of what is runnable from this directory.

---

## What's here

Individual flow files aren't enumerated here (there are ~70). This table
summarizes what's runnable.

**Run-suite suites** (`run-suite -suite <name>`):

| Suite | Flows | Coverage |
| --- | --- | --- |
| `nrf_smoke` | 6 | one happy-path flow per service |
| `nrf_nfm` | 14 | NFM register / get / patch / delete + negatives |
| `nrf_oauth` | 7 | Nnrf_AccessToken depth |
| `nrf_bstr` | 2 | Nnrf_Bootstrapping |
| `nrf_disc` | 10 | NFDiscovery filters + negatives (incl. routing-indicator, nsi-list, data-set, gpsi, target-nf-service-set-id, target-snpn, allowedNssais and allowedSnpns visibility) |
| `nrf_sub` | 7 | NFM Subscriptions CRUD + negatives, and the NetworkSliceCond, UpfCond and plmnId conditions (receiver `nrf_sub_cond_notify_receiver` on `notify-listener`, :39999) |
| `nrf_problem` | 1 | RFC 7807 ProblemDetails shape across negative paths |
| `nrf_instance_steps` | 3 | register, heart-beat and deregister as three steps; `carry_params` hands the instance id on |

**Classes with their own setup** (each needs the NRF configured or restarted in a specific way):

| Class | Flows |
| --- | --- |
| persistence / restart survival | 7 `persistence_*.yaml` + 1 `.tmpl` |
| heartbeat FSM + token expiry | `heartbeat_timeout_fsm`, `heartbeat_patch_resets_clock`, `oauth_token_expired` |
| TLS / mutual-TLS handshake | 6 (`tls_handshake_*`, `mtls_*`) |
| subscription notification round-trip | `notify_receiver.yaml` (`type: server`) |
| OAuth2 enforcement | `oauth_required_mode.yaml`, `bstr_oauth_required_still_public.yaml` |
| concurrent-request burst N=100 | 4 `conc_*.yaml`, each burst ×100 |
| replicated NRF scale soak | `soak_nrf_*.yaml`: three replicas, 1,000 NFs, 100 subscriptions, the sweep leader killed, exact notification counts; from a suite set (below) |

**The environment** is [`envs/nrf-rest.yaml`](../envs/nrf-rest.yaml): put your
NRF's address in it. Its keys are in
[The environment](https://docs.dflux.io/runik/latest/concepts/environment),
`sbi` and `rest`. It has two bindings to the same NRF:
`nrf-peer`, `role: external` on a REST transport for the REST flows, and
`nrf`, `role: nrf` on an SBI transport for the typed-SBI flows
`nrf_nfm_register_then_deregister`, `nrf_nfm_register_201_location` and
`nrf_disc_empty_result`, and for the token requests of the OAuth2 flows, which
are form bodies (TS 29.510 §6.3.4.2.2). These go to `peer: nrf`. The TLS
flows use the peers `nrf-tls`, `nrf-mtls` and `nrf-foreignca` (a TLS port such as
`:8443`), and the notification flow uses the `notify-listener`
rest-listen binding on `:39999`. Those are not in the file: add them for these
flows.

---

## Prerequisites

You need:

1. The **Runik binary** (`rk`). Use a current build: flows use engine
   features such as `extract value:` and `$jwt_decode`, and an older
   binary fails template load with errors like
   `extracts[0] requires field and store`.

2. An **NRF** to drive, reachable from the bindings in `envs/nrf-rest.yaml`.

3. An **OAuth2 signing key** configured on the NRF. Without one, the NRF
   cannot issue tokens and the OAuth flows fail.

4. An **NRF instance id** configured on the NRF, so the bootstrapping
   flow's `nrfInstanceId` assertion has something to match.

5. **Subscribers file** (`envs/subscribers.yaml`). Runik needs at least one
   subscriber even for non-UE flows (one is acquired per flow run, then
   released).

Confirm the NRF is up:

```bash
curl -fsS http://127.0.0.1:8080/nnrf-bstr/v1/bootstrapping | python3 -m json.tool
# Should show _links, status: OPERATIVE, nrfInstanceId, oauth2Required
```

---

## Run one flow (fastest signal)

```bash
rk run-flow \
    -flow nrf_bstr_get \
    -templates . \
    -c envs/nrf-rest.yaml \
    -s envs/subscribers.yaml
```

Expected tail of output:

```
Checks:    4/4 passed
RESULT: PASS
Report:    <execution-id>
```

If this fails, the rest will too: fix this first.

---

## Run the smoke suite

```bash
rk run-suite \
    -suite nrf_smoke \
    -templates . \
    -c envs/nrf-rest.yaml \
    -s envs/subscribers.yaml
```

Expected output:

```
Suite cycle 1/1
Suite:    nrf_smoke
  PASS  bootstrapping              nrf_bstr_get
  PASS  nfm_lifecycle              nrf_nfm_register_then_deregister
  PASS  register_variations        nrf_nfm_register_201_location
  PASS  nfm_list_hal               nrf_nfm_list_hal
  PASS  oauth_basic                nrf_oauth_token
  PASS  oauth_headers_and_negative nrf_oauth_token_headers
RESULT: PASS
```

`final_checks` pin `flows_succeeded == 6`, `flows_failed == 0`,
`checks_failed == 0`.

## Run a per-service suite

```bash
rk run-suite -suite nrf_nfm     -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
rk run-suite -suite nrf_oauth   -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
rk run-suite -suite nrf_bstr    -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
rk run-suite -suite nrf_disc    -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
rk run-suite -suite nrf_sub     -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
rk run-suite -suite nrf_problem -templates . -c envs/nrf-rest.yaml -s envs/subscribers.yaml
```

These are full depth/negative suites (flow counts in "What's here"
above), each gating pass/fail via `final_checks`
(`flows_succeeded`/`flows_failed`/`checks_failed`). They run against an
NRF with OAuth2 not required. `nrf_bstr` is mode-agnostic: the bootstrap
body is identical whether or not the NRF requires OAuth2.

### One instance over three steps, with or without an NRF

`nrf_instance_steps` registers an NF in its first step and uses the same
instance id in the next two: `carry_params: true` on a step hands its UE params
to the step after it. Its flows are typed SBI, so its environment is
`envs/nrf-sbi.yaml`:

```bash
rk run-suite -suite nrf_instance_steps -templates . -c envs/nrf-sbi.yaml -gen-subscriber
```

With no NRF at hand, start `nrf_nfm_instance_server` first. It is one run that
answers all three steps, and it fails when they do not name the same instance:

```bash
rk run-flow -flow nrf_nfm_instance_server -templates . \
    -c envs/nrf-sbi-server.yaml -gen-subscriber -timeout 60s &
```

---

## Flows that need their own setup

Some test classes can't run under plain `run-suite`: they need the NRF
configured in a specific way, restarted mid-test, or driven by a
concurrent client. Each section below says what the setup must do. Start
a fresh NRF for each class so that state from one class does not leak
into the next.

### Replicated NRF scale soak

The `soak_nrf_*` flows are the steps of a soak of three NRF replicas on one
database: the replicas register, discover, heart-beat and ask for tokens
for 1,000 NFs, the sweep leader is killed mid-run, and the listener flows
claim exact notification counts. The suite that runs them kills a
process, so it is not in this repository: it lives with the suite set that
starts the replicas (`rk docs guides/suite-sets`), and reads this
repository as a second templates directory. The flows' headers say what
params and peers they need; the notification listener is 127.0.0.1:39999,
as for `nrf_sub`.

### Persistence (restart survival)

Each persistence test is a **pair** of flows with an **NRF restart** in
between, which a suite cannot express. Give each pair its own fresh
persistent database, then: start the NRF → run flow A → stop the NRF →
restart it against the same database → run flow B.

| Flow A | Flow B |
| --- | --- |
| `persistence_nfm_register` | `persistence_nfm_verify_registered` |
| `persistence_sub_create` | `persistence_sub_verify.yaml.tmpl` (rendered) |
| `persistence_oauth_consumer_registered` | `persistence_oauth_token_after_restart` |
| `persistence_multi_nf_register` | `persistence_multi_nf_list` |

**Why the subscription pair is different.** NF-instance pairs use a
fixed client-chosen UUID in the `PUT` path, so flow A and flow B share a
hard-coded ID with no handoff. Subscription IDs are *server-assigned*
(POST returns them), and Runik has no way to inject a value into a flow at
invocation time. So `persistence_sub_verify.yaml.tmpl` is a template:
take the `subscriptionId` and `validityTime` from flow A's output and
render them, for example with `envsubst '${SUB_ID},${SUB_VALIDITY}'`, into
a templates dir before running flow B. The `.tmpl` is **not** a runnable
flow, and Runik's template loader ignores it because it reads only
`.yaml` files.

### Heartbeat timeouts and token expiry

The two heartbeat flows (`heartbeat_timeout_fsm.yaml`,
`heartbeat_patch_resets_clock.yaml`) need an NRF whose heartbeat monitor
ticks every 20 seconds, and a **fresh NRF for each flow**. The monitor
ticks from *server start*, but a flow's `on_timeout` delays are anchored at
*register*. Run at an arbitrary phase (e.g. second in a long-lived-NRF
suite), a tick could land in the wrong spot and a probe window would
miss; registering right after the NRF starts pins the phase.

Both flows use the `on_timeout` state primitive as a delay ("wait N, then
probe"), since Runik has no sleep action. Run them with
`run-flow -timeout 90s`.

**Token expiry**: `oauth_token_expired.yaml` needs an NRF configured with
a 30s token lifetime and a signing key. It uses the `$jwt_decode` template
op to read the token's `exp` claim client-side: it asserts `exp` is in the
future at issue (and `expires_in` matches the 30s lifetime), then after a
35s `on_timeout` wait asserts the same `exp` is now in the past. No
protected endpoint or token introspection is needed: `$jwt_decode` (which
does NOT verify the signature; it is a test-introspection helper) reads
the claim directly.

### TLS and mutual TLS

Each TLS test needs the NRF serving TLS with a specific **server cert**
and **client-auth policy**, so restart the NRF for each one. Generate a
throwaway PKI (a CA, a foreign CA, server certs and a client cert) first.
The negative flows assert the handshake *fails*: Runik delivers the
transport error as the synthetic `Error` event and the flow checks
`ue.LastError.Cause`.

| Flow | Server cert | Client auth | Expected |
| --- | --- | --- | --- |
| `tls_handshake_ok` | good | none | 200 |
| `tls_handshake_bad_ca` | good (client trusts only a foreign CA) | none | unknown authority |
| `tls_handshake_bad_san` | SAN does not include the connect host | none | host-validation error |
| `tls_handshake_expired_cert` | expired | none | expiry error |
| `mtls_handshake_ok` | good | require | 200 |
| `mtls_missing_client_cert` | good | require | handshake refused |

**`mtls_missing_client_cert` asserts refusal, not one error string.**
Which error a refused client observes is nondeterministic: the server
writes a TLS alert and tears the connection down, so the client races
between reading the alert and erroring on its own in-flight write. The
same correct rejection can show up as
`remote error: tls: certificate required`, as `write: broken pipe`, or as
`http2: client conn could not be established`. The flow therefore accepts
the SET of refusal renderings, explicitly rejects `connection refused` /
`no such host` (which mean the NRF was never reached, not that it
refused), and fails unconditionally if the handshake SUCCEEDS. As a
negative control, run the same flow against an NRF whose client-auth
policy is `request` instead of `require`: it must fail. That proves the
broadened set still discriminates rather than merely tolerating
everything.

Runik reads the client TLS material (`ca_file` / `cert_file` /
`key_file`) from `envs/nrf-rest.yaml`; relative paths resolve from the
directory you run `rk` in.

**Not covered:**

- **Client cert from an untrusted CA**: a TLS client that filters its
  client cert against the server's advertised acceptable-CA list never
  sends a cert signed by a CA the server doesn't trust, so the server
  replies "certificate required" (identical to the missing-cert case),
  not an `unknown_ca` rejection. Exercising server-side rejection of a
  presented-but-untrusted client cert needs a client that ignores the CA
  hint, which a static client cert config can't express.
- **Revoked client cert.**

### Notification round-trip (rest-listen)

This is the one test where Runik acts as a **REST server**: the
`notify_receiver.yaml` flow (`type: server`) binds the `rest-listen`
binding on `:39999` and waits for the NRF to POST a status notification.
To drive the round-trip:

1. Start `notify_receiver` in the background (it listens on `:39999`).
2. Create a subscription whose `nfStatusNotificationUri` points at the
   listener (`http://127.0.0.1:39999/notify`); expect 201.
3. Register an NF; expect 201. The NRF now fires an `NF_REGISTERED`
   notification.

The listener receives it, asserts the body (`event == NF_REGISTERED`,
`nfInstanceUri` present), and replies `204`.

Server-flow mechanics worth knowing for a REST server flow: an inbound request raises the event **`rest.<METHOD>.<URL>`**
(here `rest.POST./notify`), the inbound body resolves via `rest.body.*`,
and the flow replies by sending a message whose name ends in **`_Answer`**
with `{"status": 204}`; Runik writes that back as the HTTP response to
the held request. A `type: server` flow runs for its whole `-duration`, so
trigger the notification inside that window.

### OAuth2 enforcement

`oauth_required_mode.yaml` proves an NRF that requires OAuth2 rejects
unauthenticated calls to protected services *and* accepts a valid bearer
token, while keeping bootstrap + the token endpoint public.
`bstr_oauth_required_still_public.yaml` checks the bootstrap half on its
own. Both need an NRF that requires OAuth2.

**The chicken-and-egg.** With OAuth2 required, the NFM register endpoint
is itself gated, so a consumer can't self-register to get its first
token. Use the persistence mechanism: register the consumer AMF
`cccc0009-0000-4000-8000-000000000009` that `oauth_required_mode` expects
against an NRF with persistent storage and OAuth2 off, then restart it
with OAuth2 required against the same database (the profile survives). The flow then
runs against the restarted NRF: no-auth NFM → 401, bstr → 200, token
issued for the seeded consumer → 200, and the same NFM GET with
`Authorization: Bearer {{ue.Params.token}}` → 200.

### Concurrency (burst)

The concurrency flows run as a black-box burst: **N=100 truly-concurrent
requests** at a fresh NRF per scenario, for example
`rk run-flow -flow nrf_conc_register -repetitions 100 -rate 0 …`. Each
burst is followed by a check of the cross-UE invariant that no single flow
can see on its own.

The four flows are single-purpose and do **no cleanup** so post-burst
counts are meaningful:

| Flow | Burst | Cross-UE invariant (checked after the burst) |
| --- | --- | --- |
| `conc_register` | 100 PUTs, distinct `{{$uuid}}` | NF list count == 100 |
| `conc_register_same` | 100 PUTs, one shared UUID | NF list count == 1 |
| `conc_subscribe` | 100 subscription POSTs | 100 **distinct** subscriptionIds |
| `conc_register_discover` | register ∥ discover | NF list count == 100, no torn discover |

Mechanics worth knowing:

- **Fresh NRF per scenario.** Three of the four assertions are a
  post-burst population count; sharing one NRF across flows would sum
  those populations.
- **Why the invariant is checked outside the flow.** A Runik flow is
  sequential and can't see other UEs' results, so "exactly N NFs exist" /
  "all subscriptionIds distinct" are checked after the burst: list the NF
  instances, or (subscriptions have no GET-collection endpoint) collect
  the 100 server-assigned IDs from the burst's `-trace` output and check
  that all 100 are unique.

---

## Inspecting a run

A run prints a summary. To keep the full report, write it to a file and
read it back as a table:

```bash
rk run-suite -suite nrf_smoke -templates . \
    -c envs/nrf-rest.yaml -s envs/subscribers.yaml \
    -output json -output-file report.json
rk report summarize report.json            # a table of the run
rk report compare before.json after.json   # two runs side by side
```

`-output junit` writes the same result as JUnit XML for CI.

Add `-trace` to any `run-flow` / `run-suite` invocation to see TX/RX
hex dumps and per-FSM-transition logs in real time.

---

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `error: no subscribers configured` | Missing `-s` flag | Add `-s envs/subscribers.yaml` |
| `rest.send: no client binding for nf ""` | Flow missing `peer:` field on a `send` action | Every `send` needs `peer: nrf-peer` |
| Flow times out after 30s, RX=0 | NRF not reachable | `curl` the bootstrapping endpoint first |
| Flow times out, RX=1 | Response event name wrong | Use `event: rest.<MessageName>_Answer` (note the `rest.` prefix) |
| `check failed status=<missing>` | Field path missing `rest.` prefix | Use `rest.status`, `rest.body.X`, `rest.headers.X` |
| OAuth: 500 on the token request | NRF has no signing key configured | Configure an OAuth2 signing key on the NRF |
| OAuth: 400 `invalid_client` | Token requested for an unregistered nfInstanceId | Register an NF first (the OAuth flows do this) |
| `nrfInstanceId` missing in bootstrapping body | NRF has no instance id configured | Configure an NRF instance id |
| `send "SBI_Request" goes out on sbi but env declares no sbi transport` | The token requests go to `peer: nrf`, and the environment has only `nrf-peer` | Add the NF `nrf` on an sbi transport, as in `envs/nrf-rest.yaml` |
| OAuth: 400 or 415 on every token request you wrote yourself | The parameters are in the URL or in a JSON body | Send them in `raw_body`, with the Content-Type `application/x-www-form-urlencoded`, as `oauth_token.yaml` does |
