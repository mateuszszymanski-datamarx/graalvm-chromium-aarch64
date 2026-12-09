# graalvm-chromium-aarch64

Builds Chromium's `jdk-tools-graalvm` (a GraalVM native-image of `javac`/`javap`/`jdeps`) for
**linux-aarch64**. Upstream builds it only for linux-amd64.

Chromium's Android build runs `javac` through this binary when the host is linux-x64. On the Lima
arm64 dev VM, the build's Python runs as x86_64 under Rosetta, so it also picks
`jdk-tools-graalvm`, and until now that meant the x64 binary under Rosetta. A native one skips the
translation.

Development use only: the result goes into local Lima builds, never release builds.

## How it works

`.github/workflows/build.yml` (manual `workflow_dispatch`, runs on `ubuntu-24.04-arm`):

1. Reads `jdk_version` from the given Chromium tag's `DEPS` (e.g. `jdk-25.0.5.1+2`). Skips the
   build if a release with that name already exists, unless **force** is set.
2. Downloads `build/3pp_common` and `third_party/jdk/3pp` at that tag from gitiles.
3. Applies `scripts/patch_for_aarch64.py`, which makes two asserted edits:
   - `3pp.py`: adds the `linux-aarch64` Temurin download.
   - `graalvm.py`: stops adding the x86-only `-march=x86-64-v2 -H:CPUFeatures=AVX,…` flags.
4. Installs gcc and zlib, plus Oracle GraalVM for linux-aarch64. DEPS doesn't pin GraalVM;
   Chromium uses Oracle's rolling `<major>i/latest` release. The workflow takes that URL from the
   fetched `graalvm.py` and switches `linux-x64` to `linux-aarch64`. Sets `GRAALVM_HOME` so
   `graalvm.py` skips its own linux-x64 download.
5. Runs `3pp.py checkout` and `install`. These run the same tracing, PGO and smoke tests as
   upstream; the smoke tests compare `javac`/`javap`/`jdeps` output with the JDK's own tools.
6. Publishes `jdk-tools-graalvm-<temurin>-linux-aarch64.tar.xz` and its `.sha256` as release
   `<temurin>`.

## Using the binary

Extract it into a Temurin aarch64 JDK of **exactly** the same version. It resolves `java.home` as
`<exe dir>/..` and reads `lib/modules` from there.

```sh
tar -xJf jdk-tools-graalvm-jdk-25.0.5.1+2-linux-aarch64.tar.xz -C <jdk_linux_arm64>
```

## Notes

- **Licence:** Oracle GraalVM is under the GraalVM Free Terms and Conditions (GFTC), which allow
  free use and redistribution. The native image embeds the GraalVM runtime, so it falls under
  GFTC too.
- **glibc floor:** the binary is built on Ubuntu 24.04 (glibc 2.39). The job summary shows the
  highest `GLIBC_` symbol version it needs. Debian 13 Lima guests have glibc 2.41.
- **Rate limit:** `3pp.py` queries the GitHub API for the Temurin release without a token
  (60 requests/hour per IP). A failure there usually clears up on rerun.
