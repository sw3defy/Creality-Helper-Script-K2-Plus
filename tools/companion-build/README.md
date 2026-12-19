# Isolated companion dependency review

The two wheel locks describe CPython 3.11 ARMv7 hard-float dependencies for the
pinned upstream companions. They were reviewed against the upstream
requirements, wheel tags and ELF glibc requirements. The included Pillow and
websockets wheels were built in an emulated ARMv7 Debian buster environment.
Their licenses are in the wheels. Additional static-library notices are in
`licenses/`. The rest of the wheels are retrieved from PyPI by exact filename
and SHA-256. No dependency resolver runs during retrieval.

```text
python3 tools/companion-build/fetch_wheels.py tools/companion-build/octoeverywhere-lock.json NEW_OCTO_DIRECTORY
python3 tools/companion-build/fetch_wheels.py tools/companion-build/mobileraker-lock.json NEW_MOBILE_DIRECTORY
```

Use the existing `tools/prepare_companion_bundle.py` and
`tools/materialize_companion_bundle.py` with the separately verified pinned
runtime and upstream source archives. These tools create an isolated review
tree. They do not install or activate services.

The build used the ARMv7 Debian buster buildpack image
`arm32v7/buildpack-deps@sha256:ff09ed26f09978f2506aab2a677256e431d42b649a990de694aaaeeef9c77bde`,
QEMU 10.2.1, CPython 3.11.18, GCC 8.3, glibc 2.28, libjpeg-turbo
1:1.5.2-2+deb10u1 and zlib 1:1.2.11.dfsg-1+deb10u2. The pinned source
archives and build invocation are documented in `build-native-wheels.sh`.
The isolated Python build environment used setuptools 80.9.0, wheel 0.45.1
and packaging 25.0. The stored wheels reproduce the reviewed bytes. Rebuilding
with another toolchain can produce different bytes and requires a new review.

The Pillow build includes JPEG and zlib support for snapshots. Optional image
formats and Tk support were not accepted. The upstream packages retain their
own licenses. The Debian notices identify the statically linked libraries;
their sources are available from the corresponding Debian source packages.
See [libjpeg-turbo](https://snapshot.debian.org/package/libjpeg-turbo/1%3A1.5.2-2%2Bdeb10u1/)
and [zlib](https://snapshot.debian.org/package/zlib/1%3A1.2.11.dfsg-1%2Bdeb10u2/).

Emulated imports and JPEG round trips passed. This does not establish native
printer runtime, authentication, service lifecycle or recovery acceptance.
The installed printer was not given either companion.
