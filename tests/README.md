# Tests

End-to-end tests, one folder for each component. (`make test` at the top of the
project runs the cheaper checks that need nothing but this tree: the version
stamps, the manual pages and their examples, and the compile checks of the
headers and demos.)

| Folder | Tests | Needs | Run |
| --- | --- | --- | --- |
| [`v32io/`](v32io/README.md) | the firmware logic and the v32io library, on the console of the emulator | the Vircon32 sources, the DevTools, TinyUSB | `make realcheck` (or `sh tests/v32io/run.sh`) |
| `vectors/` | the protocol golden vectors: `tools/v32io-encode.py` (a reference encoder) against hand-written decoded events and frame sequences | python3 only | `make test` (or `python3 tests/vectors/check.py`) |
| `outdirs/` | `tools/v32dev.py` creates the missing folder of a card or `create=` image it writes, and a file in the way still fails | python3 only | `make test` (or `python3 tests/outdirs/check.py`) |
| `v32dev/` | the v32dev emulator patch, the host tool and the library, on the patched console; with `emulator/v32dev-server/v32dev-server.patch` also applied: the built-in host, and its menu on the real Dear ImGui | the Vircon32 sources with `emulator/v32dev/v32dev.patch` (and, for the built-in host, `v32dev-server.patch`) applied (the tools can be built from them) | `make realcheck COMPONENTS=v32dev COMPUTERSOFTWARE=<folder>` (or `bash tests/v32dev/run.sh <folder>`) |

The variables each needs are listed at the top of `v32io/run.sh` and
`v32dev/run.sh`. The v32dev tests are described in
`docs/v32dev/PROTOCOL.md` (section 6).

The v32dev test (`tests/v32dev/dev_rom_test.py <runner> <bios.v32> <carts dir> <workdir>`) accepts the headless
runner of v32sim (`tests/v32sim_runner.sh`) as `<runner>`; no private runner is needed.
