# Test coverage

The organisation parent collects coverage from forked Surefire test JVMs.
`mvn clean test` writes each tested module's report to
`target/site/jacoco/jacoco.xml`, which Sonar discovers automatically; the HTML
report is alongside it in `index.html`. Reporting runs after unit tests in the
`test` phase so consumers using `clean test` before Sonar analysis are covered.
No module-specific JaCoCo plugin declaration is needed.

Existing JVM options supplied through the `argLine` Maven property (including
`-DargLine=...`) are retained. A project overriding Surefire's **configuration**
`<argLine>` must include `@{instanto.coverage.argLine}` before its own options.
Use `-Djacoco.skip=true` to disable collection and reporting. Tests must run in
a forked JVM; `forkCount=0` cannot collect agent coverage.

This measures JVM code, including TeaVM compiler extensions. It does not measure
generated JavaScript or Wasm running in a browser, or separate integration-test
processes. Coverage percentages therefore do not describe browser test coverage.

Run `python3 src/it/verify-coverage.py` to check report generation, per-module
paths, custom JVM options and the coverage opt-out against the local parent.
