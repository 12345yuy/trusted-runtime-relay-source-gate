# trusted-runtime-relay-source-gate

Shell only: pure verdict functions plus a thin JSON CLI. No network calls, no
platform SDK, no credentials. You probe your own platform however you like and
feed the observed statuses in; this shell only decides what the observations
mean.

## What it does

Some cloud platforms govern *call sources*: a direct API call from your own
server is rejected (401/403) by source governance, while the same call
originating from a trusted runtime (for example a mini-program client) succeeds
and deducts gift quota. Teams burn hours retrying the direct path, or build a
relay and never verify that gift quota is actually being deducted.

`evaluate(obs)` takes probe observations and returns a deterministic verdict:

| verdict | exit | meaning |
|---|---|---|
| `direct_allowed` | 0 | direct probe succeeded, no relay needed |
| `relay_required_working` | 0 | direct blocked, relay succeeded and deducted gift quota |
| `relay_works_no_gift_deduction` | 1 | relay works but gift quota was not deducted |
| `relay_works_deduction_unverified` | 1 | relay works, deduction not yet verified |
| `direct_blocked_relay_untested` | 1 | direct blocked, relay not probed yet |
| `relay_only_evidence` | 1 | relay succeeded, no direct probe to confirm governance |
| `inconclusive_transient` | 1 | 5xx / mixed evidence, do not conclude |
| `relay_also_blocked` | 2 | both paths blocked, stop retrying |
| `invalid_observation` | 2 | malformed probe statuses |

## Where the idea comes from

Distilled from real work wiring a cloud-development relay: direct calls were
rejected by source governance (403), calls relayed through a trusted
mini-program runtime succeeded and deducted gift quota, and the relay became
the production path. The lesson was to classify the *source* before retrying:
a blocked direct path is a governance verdict, not a transient error, and a
working relay still needs one deduction probe before you burn volume through
it. Only the shape of that experience is published here — no platform names,
accounts, endpoints, or real data.

This is not a batch dispatcher or quota scheduler: sibling shells cover
routing work across environments and claiming quota. This one only answers
"is a trusted-runtime relay required, and is it actually deducting?"

## Design notes

- Pure functions only in `src/core.py`; the CLI does file IO and nothing else.
- Fail closed on malformed observations instead of guessing.
- A 5xx is never read as governance; transient evidence stays inconclusive.
- "Relay works" and "relay deducts gift quota" are separate verdicts, because
  a relay that silently spends a different balance is a billing surprise.

## Usage

```bash
cat > observation.json <<'EOF'
{"direct_probe_status": 403, "relay_probe_status": 200,
 "gift_quota_deducted_on_relay": true, "source_governance_known": true}
EOF
python3 src/cli.py observation.json
# {"exit_code": 0, "next_step": "keep_relay_path", "reasons": [...],
#  "verdict": "relay_required_working"}
```

Observation fields: `direct_probe_status` and `relay_probe_status` (integer
HTTP status or `null`), `gift_quota_deducted_on_relay` (`true`/`false`/`null`),
`source_governance_known` (informational). See `config.example.yaml` for the
shape; never commit real endpoints, accounts, or credentials.

## Tests

```bash
python3 -m unittest discover -s test -v
```

22 tests, pure functions only.

## License

MIT. See `LICENSE`.
