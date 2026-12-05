# JavaScript assets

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
