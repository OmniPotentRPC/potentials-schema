# Changelog

This repository tags releases `vX.Y.Z`. GitHub release notes are generated from
the tag. This file records the schema changes in the unreleased version named
by `meson.build` and `pyproject.toml`.

## Deprecated

`OmniPotentRPC/potentials-schema` is superseded by `OmniPotentRPC/rgconf`
(`crates/rgconf-core/schema/potential.capnp` and `common.capnp`, v0.4.0 and
later). `Potentials.capnp` stays in this repository for historical pinned
consumers. New schema work belongs in rgconf. This entry does not change
any ordinal in `Potentials.capnp`.

## Unreleased (1.17.0)

- Add `CP2KParams` and the CP2K arms `PotentialSpec.cp2k` @6 and
  `PotentialConfig.cp2k` @17. Typed fields render a default Quickstep deck;
  `inputTemplate` carries a verbatim deck with `@RGPOT_COORD@` and
  `@RGPOT_CELL@` tokens. No existing ordinal changes. The file id stays
  `@0xbd1f89fa17369103`.
- Refuse a packaged `Potentials.capnp` symlink that resolves outside the
  package, except the source checkout's link to the repo-root schema.
  sdists and wheels copy the schema as a regular file. `CP2K` landed after
  the `v1.16.0` tag; this version records that schema.

## 1.16.0

- Append `CPMDSystemSection.hasCharge` @91, `CPMDParams.hasCharge` @13 and
  `CommonMethodSpec.hasCharge` @12 (`Bool`, default false) so backends can
  distinguish an explicit zero charge from an unset charge. No existing
  ordinal changes. The file id stays `@0xbd1f89fa17369103`.
- Carry native analytic, semiempirical and composite potential settings in
  `PotentialConfig`, including recursively configured expression terms.
- Complete the metatomic constructor settings in its existing parameter arm.
- Append `UmaParams.intraopThreads` @7 and `interopThreads` @8 (`Int32`,
  default 1) and `deterministicAlgorithms` @9 (`Bool`, default false). An
  engine applies them once when it creates the model, so a host that does not
  link the tensor runtime still controls its threading and determinism.
- Append `MetatomicParams.intraopThreads` @7 and `interopThreads` @8 (same
  meaning), `nSymmetryRotations` @9 (`Int64`, 0), `randomRotation` @10,
  `so3ProbeScatter` @11 (`Bool`, false) and `torchDeterminism` @12
  (`MetatomicParams.TorchDeterminism`, `fast` or `deterministic`). They mirror
  rgpot's `MetatomicConfig`. `deterministic` is the deterministic-algorithms
  request for this arm, so it has no separate flag. The second value is not
  named `strict`: `STRICT` is a Windows SDK macro, and the generated C++ enum
  would not compile with `windows.h` included. No existing ordinal changes. The
  file id stays `@0xbd1f89fa17369103`.
- Append `Capabilities.buildVersion` @18 and `Capabilities.buildRevision` @19.
  Both are `Text` and empty when the producing build has no version or source
  revision. No existing ordinal changes. The file id stays
  `@0xbd1f89fa17369103`.
- Append `Potential.getCapabilities` @12 `() -> (capabilities :Capabilities)`
  so a client can read that message before `calculate`.
