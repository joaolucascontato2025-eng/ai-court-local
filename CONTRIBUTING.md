# Contributing

1. Open an issue describing the problem, reproduction and expected behavior.
2. Keep changes focused; discuss new runtime dependencies first.
3. Add tests for failures as well as success.
4. Run `python -m unittest discover -s tests -v`.
5. Explain the change and test results. Label synthetic evidence and test doubles explicitly.

For benchmarks, include model/version, inference settings, case source/license, expected outcomes, measurements and limitations. Never include credentials, customer data or proprietary content without permission. Maintainers must verify provenance and licensing before merging.
