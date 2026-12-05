# Downstream compatibility

After a successful default-branch `deploy`, the shared workflow builds the registered
transitive consumers in a separate **Downstream compatibility** job in the same run.
A failing consumer makes that run fail. A verification or publication failure prevents
the cascade from starting; publication already completed when downstream checks run.
These are source compatibility checks, not atomic publication gates.

The catalog in [`.github/downstream-projects.json`](../.github/downstream-projects.json)
records repository dependencies, including parents, integration tests and optional
modules. It also tracks `teavm-compat` → `charba-tea` → `sarto-scene`, so a Charba
publication verifies Scene and its transitive consumers. Playwright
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
and packages. Its job token alone normally cannot read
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
