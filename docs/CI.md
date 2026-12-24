# Shared CI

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
`timeout-minutes`, `name`, `artifact-name`, `artifact-path`, `artifact-store`. `parents` is empty by default; use it only to test a parent that is not available to the job yet:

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

### Handing files to a later job

GitHub Actions storage has an organisation-wide quota, and every upload fails once
it is full. Only Pages deploys need that storage. For files that a later job in the
same run needs, keep them on packages.instanto.io with `artifact-store: packages`,
and fetch them with the `ci-files` action:

```yaml
jobs:
  demo:
    uses: instanto-io/instanto-poms/.github/workflows/maven-build.yml@main
    with:
      goals: package
      artifact-name: demo
      artifact-path: demo/target/site
      artifact-store: packages
    secrets: inherit

  browser-tests:
    needs: demo
    runs-on: [self-hosted, instanto-container]
    steps:
      - uses: instanto-io/instanto-poms/.github/actions/ci-files@main
        with:
          name: demo
          path: demo/target/site
          username: ${{ secrets.FORGEJO_PACKAGE_USER }}
          token: ${{ secrets.FORGEJO_PACKAGE_TOKEN }}
```

`artifact-path` takes one path or glob per line, and files keep the same relative
paths that `actions/upload-artifact` gives them: relative to the directory the paths
have in common. Hidden files are left out, symbolic links are refused, and a path
that matches nothing fails the build.

Publishing needs a token with package-write access; fetching needs only read access.
Each run attempt stores its files as version `<run-id>-<attempt>` of the package
`ci-files-<owner>-<repository>`, with a checksum that is verified on both sides.
Rerunning only the later job fetches the files from the earlier attempt. The nightly
deletes these files once they are 7 days old, for every repository; packages with any
other name are never touched. `coverage-artifact` reads GitHub storage only.

## Java when it cannot be downloaded

Builds keep working when the site that provides Java is offline. The `java` action
installs the version you ask for and checks its signature. If either step fails, it
uses the JDK that the runner already has and adds a warning to the run. The versions
must match: a build that asks for Java 21 stops if the runner only has Java 17.

Use it in a workflow in place of `actions/setup-java`:

```yaml
      - uses: instanto-io/instanto-poms/.github/actions/java@main
        with:
          java-version: '21'
```

Add `cache: maven` to keep Maven's downloads between jobs. The self-hosted runner
image has Java 21.

## Runner-local Maven downloads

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
