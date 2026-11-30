# Instanto Maven parents

Shared Maven parents for Instanto libraries and applications. Choose the
organisation parent for a Java project or the TeaVM parent for a browser
project. Each parent POM describes its managed plugins and properties.

| Parent | Role |
|---|---|
| `io.instanto:instanto-org-pom` | The build contract for every Instanto project: Java 21, pinned plugin versions, Spotless, SpotBugs, JaCoCo coverage, source and Javadoc archives, release profiles. |
| `io.instanto:instanto-teavm-pom` | Adds TeaVM for browser projects: one TeaVM version, managed dependencies, and source maps with the Java files needed to debug them. |

## Use a parent

Set the project's Maven parent to `instanto-org-pom`, or to
`instanto-teavm-pom` for browser projects. Use the published version selected
for your project. The TeaVM parent adds managed TeaVM dependencies, the
compiler plugin and source-map defaults.

A project that cannot change parent can import `instanto-teavm-pom` into
`dependencyManagement`. An import carries managed dependency versions only;
it does not carry the TeaVM property or plugin configuration, nor the TeaVM
compiler patches. It does carry the managed `teavm-classlib` without upstream's
`teavm-jso-impl`, which the JSO patch replaces, so a module that imports the
POM and compiles or tests with TeaVM declares the patches itself:

```xml
<dependency>
  <groupId>io.instanto</groupId>
  <artifactId>instanto-teavm-jso-patch</artifactId>
  <scope>provided</scope>
</dependency>
<dependency>
  <groupId>io.instanto</groupId>
  <artifactId>instanto-teavm-core-patch</artifactId>
  <scope>test</scope>
</dependency>
```

It also keeps `org.teavm:teavm-core` and `org.teavm:teavm-jso-impl` off its
surefire classpath with `classpathDependencyExcludes`, and adds the core patch
as a `teavm-maven-plugin` dependency where it compiles an application. Without
the JSO patch, TeaVM fails with `Class org.teavm.jso.impl.JSWrapper was not
found`. A build with `-Dinstanto.teavm.stockCompiler` needs none of this.

Each project supplies its own name. Its root POM also names its repository
in the instanto-io organisation:

```xml
<properties>
  <instanto.repository>sarto-relay</instanto.repository>
</properties>
```

Every module then links to `https://github.com/instanto-io/sarto-relay`, in
its project URL and its SCM addresses. Modules inherit the links unchanged:
Maven does not add their paths to them. A project without the property links
to this repository. See the [parent POM](pom.xml) and
[TeaVM parent](instanto-teavm-pom/pom.xml) for the current settings.

## Async support

TeaVM 0.17 compiles without coroutines unless asked, so a program that reaches
`Thread.sleep`, `Object.wait`, `JSPromise.await` or another `@Async` method
fails to compile, naming the method and how it is reached. The TeaVM parent
leaves async off; Sarto's application and service parents turn it on, because
Sarto services wait for calls by suspending. A TeaVM test that suspends needs
`@org.teavm.junit.AsyncEnabled` on its class or method.

## JavaScript assets

The TeaVM parent disables the compiler's minification. Keep TeaVM optimisation
enabled as appropriate; Terser handles the final JavaScript names and compression,
in a release build only. Every other build deploys readable JavaScript with its
source maps; build with `-Prelease` for a final release, which also requires
release versions. The managed `exec-maven-plugin` execution uses Terser
**5.51.2** through `npx`.
Build machines need Node.js and npm on `PATH`; the first invocation downloads
Terser into npm's cache. No global Terser installation is needed.

In a module that produces a JavaScript asset, set its output location and enable
the execution, then declare `exec-maven-plugin` **after** `teavm-maven-plugin`:

```xml
<properties>
  <instanto.terser.phase>prepare-package</instanto.terser.phase>
  <instanto.terser.directory>${project.build.directory}/teavm</instanto.terser.directory>
  <instanto.terser.file>application.js</instanto.terser.file>
</properties>
<!-- Inside build/plugins, after the TeaVM plugin and before asset staging: -->
<plugin>
  <groupId>org.codehaus.mojo</groupId>
  <artifactId>exec-maven-plugin</artifactId>
</plugin>
```

`mvn package` compiles the asset, minifies it in place, composes its existing
`.map` back to Java, and then packages or stages it. The compiler must run no
later than the selected Terser phase. Keep the inherited source-map generation
enabled: a missing or invalid input map fails the build rather than silently
losing Java debugging. Asset names, public exports and property names are retained.
ES modules are accepted, with conservative settings that do not rename top-level
bindings. These settings also work with classic scripts and UMD bundles.

Use `-Dinstanto.terser.skip=true` for an unminified development build. This does
not turn TeaVM minification back on. `instanto.terser.executable` can select an
explicit `npx` executable. Modules that do not opt in have no Terser lifecycle
execution. Additional assets need separate executions with their own arguments.

Run `python3 src/it/verify-terser.py` to compile real classic and ES-module
fixtures, execute their exports, check Java source maps and packaged contents,
and verify the skip option. The fixtures use stock TeaVM, including the
`@JSBody` name-clash reproducer.

## Test coverage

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

## Shared CI

`.github/workflows/maven-build.yml` is a reusable workflow that checks out the
repository, sets up the required Maven repositories and runs the requested goals.
Jobs run on the self-hosted pool unless a caller says otherwise.

```yaml
jobs:
  verify:
    uses: instanto-io/instanto-poms/.github/workflows/maven-build.yml@main
    with:
      name: Verify modules
    secrets: inherit
```

Pass the credentials your build needs through GitHub Actions secrets.

A build that needs a platform the self-hosted pool does not have — the JavaFX
artifacts for Windows and arm64, for instance — passes hosted labels instead:

```yaml
  javafx:
    strategy:
      matrix:
        include:
          - target: windows-x64
            labels: '["windows-2022"]'
          - target: linux-arm64
            labels: '["ubuntu-24.04-arm"]'
    uses: instanto-io/instanto-poms/.github/workflows/maven-build.yml@main
    with:
      runner-labels: ${{ matrix.labels }}
      maven-args: -P javafx-${{ matrix.target }}
```

Inputs: `runner-labels`, `java-version`, `parents`, `goals`, `maven-args`, `install-playwright`,
`timeout-minutes`, `name`, `artifact-name`, `artifact-path`. `parents` is empty by default; use it only to test a parent that is not available to the job yet:

```yaml
      parents: |
        instanto-io/sarto-poms sarto-library-pom/pom.xml
```

For tests that use Playwright Java, set `install-playwright: true`. When the tests
start Playwright, its driver downloads the browser versions it needs into a fresh
job-local directory. This avoids depending on the versions baked into the runner.
The workflow removes that directory after the job, including failed builds. The
runner still needs the browsers' operating-system libraries and network access
to download the engines. The option defaults to `false` and does not change the
runner allocation.

To hand a build output to a later workflow, such as a showcase deployed to GitHub
Pages, name it and give its path. The upload happens only when the build passes:

```yaml
    with:
      goals: clean verify
      artifact-name: showcase-pages
      artifact-path: showcase/target/site
```

### Runner-local Maven downloads

The shared build keeps downloaded Central releases in
`~/.local/share/instanto-maven-cache/v1` and seeds each job's separate Maven
repository from that cache. Maven wrapper distributions also stay there, so
wrapper-based builds do not download Maven on every job. The runner's cleanup
hook can still clear `~/.m2` between jobs.

Only files Maven records as downloads from Central or its selected mirror enter
the release cache. Locally installed versions, snapshots, `io.instanto`
artifacts, failed-download markers, settings and credentials are excluded.
Snapshot updates and private-registry authentication remain unchanged. The cache
is saved after failed builds too, retaining successful public downloads.

When Central is rate-limited or unavailable, the job uses Google's public Central
mirror for the wrapper and for repository ID `central` only. Private repositories
are not mirrored. Set the repository/organisation variable
`MAVEN_CENTRAL_MIRROR_URL` to an HTTPS Central proxy URL to use another mirror.
The runner cache is separate from that HTTP mirror. It persists for the life of
the runner container, including normal restarts. To retain it through container
recreation, mount a dedicated named volume at the cache path and give the runner
account write access. Each runner should have its own volume. It can be deleted
when the runner is idle to reclaim disk space.

### Downstream compatibility

After a successful default-branch `deploy`, the shared workflow builds the registered
transitive consumers in a separate **Downstream compatibility** job in the same run.
A failing consumer makes that run fail. A verification or publication failure prevents
the cascade from starting; publication already completed when downstream checks run.
These are source compatibility checks, not atomic publication gates.

The catalog in [`.github/downstream-projects.json`](.github/downstream-projects.json)
records repository dependencies, including parents, integration tests and optional
modules. It includes `cstainton/ports`, whose reactor contains `gsdk-widgets-emul`.
It also tracks `teavm-compat` → `teavm-charba` → `sarto-scene`, so a Charba
publication verifies Scene and its transitive consumers, including Ports. Playwright
consumers install the engine revisions matching their own Playwright dependency into a
job-local cache. This avoids mismatches with the container image's preinstalled engines;
the cache is removed with the isolated downstream workspace. Browser system libraries
still come from the runner image.
Tealeaf is another registered consumer of `teavm-compat`, so compatibility-tooling
changes also rebuild and browser-test its Leaflet port.
Update the catalog when adding a repository or changing an inter-repository dependency;
this is an explicit registry, not automatic discovery of every GitHub repository.
An unregistered upstream currently has no downstream work. New consumers must be added
before their compatibility can be checked. Conservative optional-module edges can
schedule more builds than a single default Maven reactor strictly needs.

Each run pins consumer default-branch commits before building and records their SHAs
in the job summary and job log. Per-build logs, JSON results and the summary are
published as a `downstream-compatibility.tar.gz` generic package on
packages.instanto.io, with a download link and SHA-256 in the job summary. The parent
coverage and Terser verification logs use the same storage. These diagnostics no
longer consume GitHub Actions artifact storage; the optional `artifact-name` output
for workflows that exchange build outputs through GitHub remains unchanged.

For TeaVM coverage, set `publish-coverage-file` to the XML file in the producer job.
Pushes and manual runs publish it as a Forgejo generic package. Pull requests
check that the report was generated. In the Sonar job, depend on the producer,
pass its `coverage-report-url` output, and set `restore-coverage-file` to the XML
path Sonar reads. The workflow restores the report after Maven verification,
including when only the consumer job is rerun.

Packages use `ci-<repository-owner>-<repository-name>-<report-name>` and version
`<run-id>-<run-attempt>-<publication-id>`. Each upload gets a unique publication ID,
so separate jobs in one run and later reruns preserve their own evidence. The publisher
downloads the uploaded archive and verifies its checksum before reporting success.
Forgejo package retention is managed on the registry; GitHub artifact retention does
not apply. Existing GitHub artifacts are not deleted by this workflow.

The upstream commit is cloned locally into the same temporary workspace as its consumers,
outside the enclosing Actions checkout. This prevents Quarkus parent-POM discovery from
loading leftover modules from a previous runner job; uncommitted source files are not copied.
Each Maven invocation pins its top-level workspace to the repository being checked, so nested
Actions checkouts cannot make Quarkus load modules from an enclosing checkout.

The cascade installs the exact upstream checkout into a fresh job-local Maven repository, then
builds consumers with remote snapshot updates disabled. Consumers run `clean install`,
including tests; catalog `checks` add the browser profiles for scene, graphics and model.
No consumer artifacts are deployed and no other workflow is dispatched, so there are
no recursive runs or cross-repository dispatch credentials.

Repository dependency cycles are grouped: each member is installed once with test
execution skipped, then every member is built again with tests against the resulting
artifacts. A bootstrap failure is a real failure; cycles that cannot bootstrap from
published snapshots need their module/repository boundary or compatibility repaired.
A failed group blocks its downstream groups while independent groups continue.
`blocked` never counts as a pass.

The caller's `PACKAGES_TOKEN` needs read access to private consumer repositories
(including `cstainton/ports`) and packages. Its job token alone normally cannot read
other private repositories. Existing Forgejo/Nexus read credentials are reused for
Maven. Publishing reports additionally requires `FORGEJO_PACKAGE_USER` and
`FORGEJO_PACKAGE_TOKEN` (or `FORGEJO_PACKAGES_TOKEN`) with package-write access to the
`instanto-io` owner. A read-only token cannot publish reports. Registry failures remain
visible failures, and the revision/result table stays in the job log and summary.
Missing access fails visibly. The job does not need dispatch or repository write access.
Runners must support the consumers' browser and native build requirements.

To check a project manually, run **Downstream compatibility** in this repository and
enter its catalog name. Manual runs also test the upstream itself. For a specialised
publication that should not repeat the cascade (such as a platform matrix), pass
`downstream-checks: false` and keep it enabled on the main publication. Verification
jobs never trigger it. The default cascade timeout is four hours.

Run the planner tests with:

```sh
python3 -m unittest discover -s .github/scripts -p 'test_*.py' -v
python3 .github/scripts/downstream.py --catalog .github/downstream-projects.json --upstream sarto-scene --plan-only
python3 .github/scripts/verify_downstream_maven.py
```

The Maven fixture installs a working upstream snapshot, verifies a consumer, then
removes the upstream method and proves that the same consumer fails compilation.

### Java import readability

The organisation parent runs Checkstyle during `process-sources`. Its
`UnnecessaryFullyQualifiedType` rule flags inline package-qualified types
that can be imported, while allowing qualifications needed to distinguish
types with the same name. It checks main, JVM, TeaVM and test sources.
Findings are advisory. Each module writes `target/checkstyle-result.xml`,
which the inherited `sonar.java.checkstyle.reportPaths` property passes to
SonarQube's Java Checkstyle importer. The check runs locally with
`mvn process-sources` on JDK 21.

### SonarQube diagnostics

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

## Quality

The shared build configuration is verified by the organisation's CI. Consumers publish a compact SpotBugs/SonarQube table on each verification run, and repositories with their own verification job also publish SARIF to code scanning.

See [Actions](https://github.com/instanto-io/instanto-poms/actions) for the latest verification result.

