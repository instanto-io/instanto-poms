# Quality checks

## Java import readability

The organisation parent runs Checkstyle during `process-sources`. Its
`UnnecessaryFullyQualifiedType` rule flags inline package-qualified types
that can be imported, while allowing qualifications needed to distinguish
types with the same name. It checks main, JVM, TeaVM and test sources.
Findings are advisory. Each module writes `target/checkstyle-result.xml`,
which the inherited `sonar.java.checkstyle.reportPaths` property passes to
SonarQube's Java Checkstyle importer. The check runs locally with
`mvn process-sources` on JDK 21.

## SonarQube diagnostics

Test support code is excluded from coverage by default: modules whose directory name
contains `testkit`, or ends in `-fixture`, `-fixtures`, `-tests` or `-test`. Testkits,
fixtures and test applications support the tests; they are not shipped product code. A
project that needs further exclusions should extend the default rather than replace it:
`<sonar.coverage.exclusions>${instanto.coverage.testSupportExclusions},…</sonar.coverage.exclusions>`.

Run analysis once on the full reactor. Partial browser-profile jobs should pass
`sonar: false` to avoid replacing the project's complete analysis and coverage.
By default the quality gate is advisory: a failed gate is reported as a warning
annotation, the diagnostic step prints its conditions, and the job still passes, so
snapshots keep publishing. Pass `sonar-quality-gate: blocking` to make a failed gate
fail the job. The diagnostic step prints the gate's conditions when the token has
access. An analysis-only token may not have permission to read results.
In that case provide optional `SONAR_READ_TOKEN` with Browse permission, or inspect
the project dashboard. Neither the token nor its value is written to build artifacts.
