#!/usr/bin/env bash
# Selects a JDK that is already on the runner for the rest of the job.
#
#   runner-jdk.sh <version>    such as 21 or 21.0.13
#
# It must match the version asked for, so a build never runs on another Java
# without anyone noticing.
set -euo pipefail

wanted=${1:?usage: runner-jdk.sh <version>}

# The version of the JDK in a directory, or nothing if there is no JDK in it.
jdk_version() {
  [ -x "$1/bin/javac" ] && [ -f "$1/release" ] || return 0
  sed -n 's/^JAVA_VERSION="\(.*\)"$/\1/p' "$1/release" | sed 's/^1\.//'
}

found=""
candidates=("${JAVA_HOME:-}")
for name in $(compgen -e | grep '^JAVA_HOME_' || true); do
  candidates+=("${!name}")
done
candidates+=("${JVM_DIRECTORY:-/usr/lib/jvm}"/*)

for home in "${candidates[@]}"; do
  [ -n "$home" ] || continue
  version=$(jdk_version "$home")
  case "$version" in
    "$wanted" | "$wanted".* | "$wanted"_*)
      found=$home
      break
      ;;
    "") ;;
    *) echo "Not used: Java $version in $home" ;;
  esac
done

if [ -z "$found" ]; then
  echo "::error::Java $wanted could not be downloaded, and this runner has no JDK of that version."
  exit 1
fi

echo "::warning::Java $wanted could not be downloaded. Using the runner's own Java $version in $found."
echo "JAVA_HOME=$found" >> "$GITHUB_ENV"
echo "$found/bin" >> "$GITHUB_PATH"
