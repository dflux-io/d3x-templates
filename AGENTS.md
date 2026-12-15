# Guide for agents

This repository is a catalog of flows and suites for `rk` (Runik), a protocol
tester for 5G and 4G cores and IMS. Use it in two ways: run a flow as it is, or
copy the closest one and change it. `README.md` says what each directory holds.

Run the commands below from the root of the repository. Never guess a message
name, an event, a field or a flag: the `rk` you have answers for its own version,
offline and without a licence. Start with `rk docs` and `rk explain`. If `rk`
does not know `catalog` or `explain`, it is too old for this repository.

## Find a flow

```sh
rk catalog -templates .                                     # what there is, per filter
rk catalog -templates . -protocol pfcp -nf smf              # filters combine
rk catalog -templates . -message PDUSessionEstablishmentRequest -category negative
rk catalog -templates . handover cancel                     # words of a name, description or file
rk catalog -templates . -uses help                          # the features -uses can filter by
rk describe -flow registration -templates .                 # one flow: states, messages, its other side
```

- `-nf` is the role `rk` plays. On SBI and REST it is the NF that is called.
- Without `rk`, search `catalog.json`. It is the output of
  `rk catalog -templates . -output json`: every flow with its `name`, `file`,
  `description`, `nf`, `send_messages`, `events`, `uses` and `peer_flow`.
- `-flow` and `-suite` take the `name:` in the file, which is not always the file
  name.

## Run a flow

1. Take an environment from `envs/`. `envs/README.md` says which flows each one is
   for. Copy it outside this repository and change the lines marked `CHANGE` to
   your own network.
2. Check it, then the flow and the licence with it. Neither sends anything:

   ```sh
   rk lint -c envs/gnb-ngap.yaml -flow registration -templates .
   rk validate -flow registration -templates . -c envs/gnb-ngap.yaml
   ```

3. Run it, with the report as JSON:

   ```sh
   rk run-flow -flow registration -templates . -c envs/gnb-ngap.yaml \
       -s envs/subscribers.yaml -output json -output-file report.json
   ```

No network function at hand? A flow with a `peer_flow:` has another side, which a
second `rk` can play. Start the side that listens first (`type: server`). This
pair needs a licence only on the side that listens:

```sh
rk run-flow -flow ims_scscf_register_aka -templates . -c envs/scscf-sip.yaml -s envs/subscribers.yaml &
rk run-flow -flow ims_ue_register_aka -templates . -c envs/ue-sip.yaml -s envs/subscribers.yaml
```

A server that answers several flows names the plainest of them in its own
`peer_flow:`; `rk describe` lists the others. Some servers have no end of their
own: `-timeout` stops them, they report a failure, and the client's verdict is
the result. Their header says so.

## The verdict is Runik's

Read the exit code of `rk run-flow` and `rk run-suite`, and `verdict` and
`verdict_reasons` in the JSON report. `rk docs reference/exit-codes` has the list:
0 pass, 1 fail, 2 wrong usage, 3 the target does not support it, 4 the run could
not be set up, 5 the licence does not grant it.

- `all_passed` is not the verdict. It only says that no check failed.
- Do not score or reclassify a result in a script. If a verdict needs a fact, the
  flow has to assert it.
- A fail is a result. Never loosen a check to make a run pass.
- Exit code 3 is an answer about the target, not an error in the flow.

## Write a flow

Copy the closest flow, or start from a skeleton, in a directory of your own:

```sh
mkdir -p ../my-flows                                        # outside this repository
rk init flow                                                # the skeletons there are
rk init flow -protocol diameter -nf mme -type client -output-file ../my-flows/my_air.yaml
rk explain flow                                             # the keys of a flow file
rk explain AIR                                              # one message: its params and its body
rk explain AIA.Authentication-Info                          # one key of a body
rk explain events.diameter                                  # how this protocol names its events
rk explain fields                                           # what a check or an extract can read
rk explain flow.final_checks                                # what a flow can claim at its end
rk preview AIR                                              # the message a send builds; sends nothing
rk lint -flow ../my-flows/my_air.yaml                       # after every edit
```

What goes wrong most often:

- **All sends of a transition go out together, at its end.** A `check` or an
  `extract` written after a `send` is refused: put them first.
- **A failing `check` fails the UE there and then**, and the target state is not
  entered. Do not put one on a branch whose end state is the finding.
- **Only the final state named `failed` fails a UE.** Any other final state counts
  as a success, so pin the one you mean in `final_checks`
  (`final_state_counts.<state>`).
- **`on_timeout` is how a flow waits**, and how a silent target is noticed. Give
  one to every state that waits for an answer.

## Add a flow to this repository

1. Put it in the directory of the NF `rk` plays, with a `name:` no other flow has.
2. State what it claims in `final_checks`. Then prove that it can fail: run it
   against a wrong answer once and see the check that should fail, fail.
3. If another flow plays its other side, name each in the other's `peer_flow:`, and
   run the two against each other.
4. `category:` is one of functional, negative, robustness, stability, lifecycle,
   load and stress.
5. `description:` and `detail:` are for the person who reads the report: what the
   flow does and what it checks, with the 3GPP clause. Comments are public too.
   Leave out ticket ids and issue numbers, private paths, lab hosts and results,
   dates, to-do notes and plans, and do not name a third-party core.
6. Run these; all must pass:

   ```sh
   rk lint -templates .
   for pack in certifications/*/; do rk lint -templates "$pack"; done
   python3 scripts/lint-customer-text.py                    # needs PyYAML
   scripts/update-catalog.sh                                # writes catalog.json; commit it
   ```

`certifications/<pack>/` holds copies of flows. `rk` leaves that directory out when
it loads this one. A fix to a flow goes into its copy too, except `peer_flow:`,
which a copy does not have because its other side is not in the pack.

## Files that are not flows

- `rk` reads every `.yaml` file under `-templates` as a flow or a suite, and one
  that is neither stops the load. It leaves out `envs/` and `fuzz/` at the top,
  directories whose name starts with a dot, and `certifications/`. Put no other
  YAML in the tree, and keep your own environments outside it. Check an
  environment with `rk lint -c envs/<file>.yaml`.
- `fuzz/targets.yaml` lists the targets of `rk fuzz`: `rk docs guides/fuzzing`.
- For load, any client flow takes `-steps`: `rk docs guides/load`.
