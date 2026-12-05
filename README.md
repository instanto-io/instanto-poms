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
`Thread.sleep`, `Object.wait`, `JSPromise.await` or another `@Async` method fails
to compile. The TeaVM parent leaves async off. See [Async support](docs/ASYNC.md)
for the parent settings and `@AsyncEnabled`.

## JavaScript assets

The TeaVM parent leaves TeaVM minification off and runs Terser 5.51.2 through
`npx` in a release build. See [JavaScript assets](docs/ASSETS.md) for module
configuration, source maps, the skip flag and the verification script.

## Test coverage

The organisation parent collects JaCoCo coverage from forked Surefire JVMs and
writes `target/site/jacoco/jacoco.xml`. See [Test coverage](docs/COVERAGE.md) for
report paths, `argLine`, browser-test limits and the opt-out.

## Shared CI

`.github/workflows/maven-build.yml` is a reusable workflow that checks out the
repository, configures Maven and runs the requested goals. See [Shared CI](docs/CI.md)
for inputs, runner labels, Playwright, artifact exchange and the runner download
cache.

## Downstream compatibility

After a successful default-branch `deploy`, the workflow builds the registered
transitive consumers. See [Downstream compatibility](docs/DOWNSTREAM.md) for the
catalog, cycle handling, tokens, manual runs and planner tests.

## Quality checks

The organisation parent runs Checkstyle for import readability and publishes
coverage exclusions and Sonar settings. See [Quality checks](docs/QUALITY.md) for
the import rule, test-support exclusions and the advisory quality gate.

## Documentation

- [Async support](docs/ASYNC.md)
- [JavaScript assets](docs/ASSETS.md)
- [Test coverage](docs/COVERAGE.md)
- [Shared CI](docs/CI.md)
- [Downstream compatibility](docs/DOWNSTREAM.md)
- [Quality checks](docs/QUALITY.md)
- [Releasing](RELEASING.md)

## Quality

The shared build configuration is verified by the organisation's CI. Consumers publish a compact SpotBugs/SonarQube table on each verification run, and repositories with their own verification job also publish SARIF to code scanning.

See [Actions](https://github.com/instanto-io/instanto-poms/actions) for the latest verification result.

