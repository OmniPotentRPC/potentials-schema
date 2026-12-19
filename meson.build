project(
  'potentials-schema',
  version: '1.17.0',
  meson_version: '>=0.60.0',
  license: 'MIT',
)

# Deprecated. New consumers: OmniPotentRPC/rgconf v0.6.0
# (https://rgconf.rgoswami.me), -Dschema_only=true,
# dependency('rgconf-schema').get_variable('potential_schema')
# (crates/rgconf-core/schema/potential.capnp).
# Historical: subproject('potentials-schema').get_variable('potentials_capnp_file')
potentials_capnp_file = files('Potentials.capnp')
potentials_capnp_dir = meson.current_source_dir()

if not meson.is_subproject()
  add_languages('cpp', native: false, required: true)
  capnp_prog = find_program('capnp', required: true)
  capnpc_cpp_prog = find_program('capnpc-c++', required: true)
  capnp_rpc_dep = dependency('capnp-rpc', required: true)
  capnpc_dep = dependency('capnpc', required: true)

  potentials_capnp_cpp = custom_target(
    'potentials-capnp-cpp',
    input: potentials_capnp_file,
    output: ['Potentials.capnp.h', 'Potentials.capnp.c++'],
    command: [
      capnp_prog,
      'compile',
      '-o' + capnpc_cpp_prog.full_path() + ':' + '@OUTDIR@',
      '--src-prefix=' + meson.current_source_dir(),
      '@INPUT@',
    ],
  )

  has_charge_test = executable(
    'has_charge_test',
    ['tests/has_charge_test.cpp', potentials_capnp_cpp],
    dependencies: [capnp_rpc_dep, capnpc_dep],
    cpp_args: [
      '-std=c++17',
      '-DPOTENTIALS_SCHEMA_PATH="' + (meson.current_source_dir() / 'Potentials.capnp') + '"',
    ],
  )

  test('has_charge', has_charge_test)

  python3 = find_program('python3', required: true)
  test(
    'python_guards',
    python3,
    args: [
      '-m', 'unittest',
      'tests.test_schema_path',
      'tests.test_workflow_pins',
      'tests.test_version_identity',
      'tests.test_cmake_schema_guard',
      'tests.test_sdist_schema',
    ],
    env: ['PYTHONPATH=' + meson.project_source_root() / 'src'],
    workdir: meson.project_source_root(),
    timeout: 180,
  )
endif
