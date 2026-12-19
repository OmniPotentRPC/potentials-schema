get_filename_component(_potentials_schema_pkg_dir
  "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)

set(_potentials_schema_candidate "${_potentials_schema_pkg_dir}/Potentials.capnp")

if(NOT EXISTS "${_potentials_schema_candidate}")
  set(potentials-schema_FOUND FALSE)
  set(potentials-schema_NOT_FOUND_MESSAGE
      "Potentials.capnp missing at ${_potentials_schema_candidate}")
  unset(_potentials_schema_candidate)
  unset(_potentials_schema_pkg_dir)
  return()
endif()

get_filename_component(_potentials_schema_real
  "${_potentials_schema_candidate}" REALPATH)
get_filename_component(_potentials_schema_pkg_real
  "${_potentials_schema_pkg_dir}" REALPATH)
file(RELATIVE_PATH _potentials_schema_rel
  "${_potentials_schema_pkg_real}" "${_potentials_schema_real}")

set(_potentials_schema_escapes FALSE)
if(IS_ABSOLUTE "${_potentials_schema_rel}"
    OR _potentials_schema_rel MATCHES "^\\.\\.(/|$)")
  set(_potentials_schema_escapes TRUE)
endif()

# Source checkout only: src/potentials_schema/Potentials.capnp ->
# <repo>/Potentials.capnp. Any other target outside the package is a
# path escape (the sdist used to ship that symlink as ../../Potentials.capnp).
if(_potentials_schema_escapes)
  get_filename_component(_potentials_schema_repo
    "${_potentials_schema_pkg_real}/../.." ABSOLUTE)
  set(_potentials_schema_dev_ok FALSE)
  if(_potentials_schema_pkg_real STREQUAL
      "${_potentials_schema_repo}/src/potentials_schema"
      AND _potentials_schema_real STREQUAL
      "${_potentials_schema_repo}/Potentials.capnp")
    set(_potentials_schema_dev_ok TRUE)
  endif()
  if(NOT _potentials_schema_dev_ok)
    set(potentials-schema_FOUND FALSE)
    set(potentials-schema_NOT_FOUND_MESSAGE
        "Potentials.capnp escapes the package directory: ${_potentials_schema_real}")
    unset(_potentials_schema_candidate)
    unset(_potentials_schema_real)
    unset(_potentials_schema_pkg_real)
    unset(_potentials_schema_rel)
    unset(_potentials_schema_escapes)
    unset(_potentials_schema_repo)
    unset(_potentials_schema_dev_ok)
    unset(_potentials_schema_pkg_dir)
    return()
  endif()
  unset(_potentials_schema_repo)
  unset(_potentials_schema_dev_ok)
endif()

set(POTENTIALS_SCHEMA_DIR "${_potentials_schema_pkg_dir}")
set(POTENTIALS_SCHEMA_FILE "${_potentials_schema_candidate}")
set(potentials-schema_FOUND TRUE)
unset(_potentials_schema_candidate)
unset(_potentials_schema_real)
unset(_potentials_schema_pkg_real)
unset(_potentials_schema_rel)
unset(_potentials_schema_escapes)
unset(_potentials_schema_pkg_dir)
