# Validation record

- YAML parsed; name equals directory name and matches lowercase hyphenated format; description and compatibility lengths checked.
- All local Markdown links in SKILL.md resolved. Python source compiled.
- `python -m unittest discover -s tests -v`: 2 test methods passed, including valid/missing/escaping manifest paths, generated H.264/AAC fixture decode and EBU measurement, incorrect-width rejection, identical/different decoded frame comparisons, and contact sheet generation/no-overwrite.
- Tests used synthetic media, not a commercial campaign. No vendor generation, AE runtime, external delivery or model behavioral benchmark was executed. Manual scenarios in tests/scenarios.md are test specifications, not passed tests.
- No automatic skill installation, permissions change, paid generation or network actions were performed.
- Official skills validator was not run; structural checks are local.
