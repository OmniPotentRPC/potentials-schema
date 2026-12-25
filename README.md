# potentials-schema

> **Deprecated.** OmniPotentRPC/potentials-schema is superseded by
> [OmniPotentRPC/rgconf](https://github.com/OmniPotentRPC/rgconf)
> (v0.6.0, [rgconf.rgoswami.me](https://rgconf.rgoswami.me),
> `crates/rgconf-core/schema/potential.capnp` and `common.capnp`).
> `Potentials.capnp` stays in this repository as a frozen historical pin.
> New schema work belongs in rgconf.

Historical Cap'n Proto contract for OmniPotentRPC potential evaluations.
`Potentials.capnp` was the shared file consumed by
[rgpot](https://github.com/OmniPotentRPC/rgpot) (the eOn-facing touchpoint),
[nwchemc](https://github.com/OmniPotentRPC/nwchemc), and
[cpmdc](https://github.com/OmniPotentRPC/cpmdc). Those projects now consume the rgconf schema.

## Layout

One file, two tiers:

- **Shared carriers** (code-agnostic physics): `ForceInput` for per-step
  geometry/cell/units, `PotentialResult` for energies, forces, Hessians,
  stress, properties, frequencies, and thermochemistry, plus the `Potential`
  RPC interface.
- **Backend arms** (code-native method config): `NWChemParams`,
  `CPMDParams` and `CP2KParams` inside the `PotentialConfig` union. Each arm mirrors its own
  code's input language (NWChem stanzas and RTDB sets, CPMD and CP2K
  `&SECTION` decks). Arms are layered side by side and never normalized into a common
  config vocabulary; the long tail of code-specific knobs stays code-specific
  through each arm's generic escape hatches (`NWChemGenericStanza`,
  `CPMDSetDirective`, `CPMDInputSection.raw`).

`CommonMethodSpec` (`PotentialConfig.common`) is the thin normalized overlay:
NOMAD-metainfo-aligned quantities (libxc functional names, Monkhorst-Pack
k mesh, smearing, SCF thresholds) that lower one-way into the native arms.
Backends apply it first; any knob the native arm also sets wins. It never
replaces the arms.

## Backend ABI profile

[PROFILE.md](PROFILE.md) defines the minimum prefix-parameterized C symbol
set a backend shim must export to be plug-compatible with rgpot's loader.

## Evolution rules

- Field ordinals are append-only. Never renumber, retype, or reuse an
  ordinal; deprecate by comment.
- New backends claim the next free `PotentialConfig` union ordinal
  without reusing an existing ordinal.
- The file ID `@0xbd1f89fa17369103` never changes.
- This file is frozen. New fields land in
  [OmniPotentRPC/rgconf](https://github.com/OmniPotentRPC/rgconf)
  `potential.capnp` ([rgconf.rgoswami.me](https://rgconf.rgoswami.me)).
  Historical consumers that vendor this file must fail CI when their copy diverges.

## Validation

```sh
capnp compile -o- Potentials.capnp > /dev/null
```

## Consuming

- **Python (pycapnp)**: `pip install potentials-schema[pycapnp]`, then
  `potentials_schema.load()` or `potentials_schema.schema_path()`.
- **From an installed wheel (numpy/metatensor style)**: the package ships a
  data-only pkg-config module and a CMake config next to the schema.
  `potentials-schema --include | --schema-path | --pkgconfig-path |
  --cmake-prefix-path | --schema-id` prints the paths for shell/meson wiring,
  and `potentials_schema.get_include()/pkgconfig_path()/cmake_prefix_path()`
  do the same from Python. With `PKG_CONFIG_PATH` extended,
  `pkg-config --variable=schemafile potentials-schema` locates the contract;
  with `CMAKE_PREFIX_PATH` extended, `find_package(potentials-schema CONFIG)`
  sets `POTENTIALS_SCHEMA_FILE`/`POTENTIALS_SCHEMA_DIR`.
- **meson**: wrap [OmniPotentRPC/rgconf](https://github.com/OmniPotentRPC/rgconf)
  v0.6.0 ([rgconf.rgoswami.me](https://rgconf.rgoswami.me)) with
  `-Dschema_only=true`; `dependency('rgconf-schema')` exposes
  `potential_schema` and `common_schema` under `crates/rgconf-core/schema/`.
  A historical subproject of this repo still exposes
  `subproject('potentials-schema').get_variable('potentials_capnp_file')`.
  From a historical wheel: `run_command('potentials-schema', '--schema-path')`.
- **CMake**: historical pins use `FetchContent_Declare` on a release tarball
  of this repo, or the wheel's `find_package` config above. New builds use
  rgconf v0.6.0.

The [shared guide](https://github.com/stackhands/.github/blob/main/RELEASING.md) describes a release. [CHANGELOG.md](CHANGELOG.md) lists the changes.

## Native potential configuration

`PotentialConfig` carries native constructor settings as well as engine settings.
For example, a platinum Morse configuration can be encoded with the schema tools:

```sh
printf '%s\n' '(morse = (de = 0.7102, a = 1.6047, re = 2.897, cutoff = 9.5))' | \
  capnp encode Potentials.capnp PotentialConfig > platinum.bin
capnp decode Potentials.capnp PotentialConfig < platinum.bin
```

The selected union arm identifies the parameter type. A consumer must reject an
arm that does not match the selected backend. `builtin.config` lets a named
native backend carry the same settings inside a `PotentialSpec`; expression
terms use `PotSpec.potential` for such leaves and `PotSpec.expr` for nested sums.
