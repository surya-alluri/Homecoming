# Contributing

Thanks for helping make home-arrival detection app-free and private. 🏠

## Ground rules

- **Your own network only.** This project is for detecting devices on a
  network you own, with the knowledge and consent of the people involved.
  Features aimed at tracking people without consent will not be merged.
- **Never commit personal data.** No real MAC addresses, IP addresses of
  private homes, webhook IDs, SSIDs, schedules, or logs with real arrivals —
  in code, tests, issues, or screenshots. Use `aa:bb:cc:dd:ee:01`-style fakes.
- **Zero dependencies is a feature.** The watcher runs on decade-old hardware
  with only the Python standard library. A new dependency needs a very good
  reason.
- **Small and readable beats clever.** This codebase is meant to be learned
  from. Comment the *why*, especially around packets and timing.

## Development setup

```bash
git clone https://github.com/surya-alluri/Homecoming.git
cd Homecoming
python3 -m unittest discover -s tests -v   # no network or root needed
```

To try it live on your own LAN, copy `examples/config.example.json` to
`config.json` (git-ignored), fill in your interface/MACs, and run with
`--dry-run` first. See `docs/TROUBLESHOOTING.md` if it doesn't fire.

## Improving documentation

Documentation contributions are as welcome as code — this project is
meant to be understood by a first-time reader.

- Start from the [documentation map](docs/README.md): each guide
  answers one kind of question. Put new material in the guide that
  matches the reader's goal, and link to it instead of duplicating.
- Write plainly first, technically second. Explain a term where it is
  first used, or link to the [glossary](docs/GLOSSARY.md).
- Every command in the docs must be copy-paste correct, including
  capitalisation (`cd Homecoming`, not `cd homecoming` — Linux paths
  are case-sensitive).
- Examples use fake values only: `aa:bb:cc:dd:ee:01`-style MACs,
  documentation IPs, placeholder webhook IDs. Never a real home's data.
- If behaviour or config changes, update the README reference, the
  relevant guide, and the changelog in the same pull request.

## Pull requests

1. Fork, branch, make the change.
2. Add or update tests for behaviour changes (`tests/test_homecoming.py`).
3. Run the full test suite; keep it green.
4. Update README/docs if behaviour or config changed.
5. Describe *what broke at home* that motivated the change, if applicable —
   real-world failure stories are the best design documents this project has.

## Issues

Bug reports are gold when they include: config with MACs masked, dry-run logs
around the failed arrival, router model, and network layout (guest network?
client isolation? mesh? VLANs?). Feature ideas are welcome too — check the
roadmap in the README first.

## Code of conduct

Be kind, be specific, assume good faith. See
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Licence

Homecoming is dual-licensed under MIT OR Apache-2.0. By contributing, you
agree your contribution is licensed under the same terms.
