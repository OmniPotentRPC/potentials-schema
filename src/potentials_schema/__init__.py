"""Canonical Cap'n Proto contract for OmniPotentRPC potential evaluations.

Ships ``Potentials.capnp`` (ForceInput, PotentialResult, PotentialConfig with
layered nwchem/cpmd backend arms) plus build-system helpers in the style of
``numpy.get_include()`` / metatensor's cmake helpers:

- :func:`schema_path` / :func:`get_include` for capnp import paths,
- :func:`pkgconfig_path` for ``PKG_CONFIG_PATH`` (data-only ``.pc`` exposing
  ``schemafile`` / ``schemadir`` variables),
- :func:`cmake_prefix_path` for ``CMAKE_PREFIX_PATH`` so
  ``find_package(potentials-schema CONFIG)`` defines
  ``POTENTIALS_SCHEMA_FILE`` / ``POTENTIALS_SCHEMA_DIR``,
- :func:`load` for pycapnp users.

The same paths are printable from a shell via ``potentials-schema --help``
(or ``python -m potentials_schema``) for meson ``run_command()`` wiring.
"""

from importlib.resources import files
from pathlib import Path

__all__ = [
    "SCHEMA_ID",
    "SchemaPathError",
    "__version__",
    "cmake_prefix_path",
    "get_include",
    "load",
    "pkgconfig_path",
    "resolve_schema_file",
    "schema_path",
]

__version__ = "1.17.0"

SCHEMA_ID = 0xBD1F89FA17369103


class SchemaPathError(ValueError):
    """The packaged schema is missing or resolves outside its package tree."""


def _package_dir() -> Path:
    anchor = files("potentials_schema").joinpath("__init__.py")
    return Path(str(anchor)).resolve().parent


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _repo_root_if_source_tree(package_dir: Path):
    resolved = package_dir.resolve()
    if len(resolved.parents) < 2:
        return None
    repo_root = resolved.parents[1]
    expected = repo_root / "src" / "potentials_schema"
    if resolved != expected.resolve():
        return None
    return repo_root


def resolve_schema_file(package_dir: Path) -> Path:
    """Return ``Potentials.capnp`` for *package_dir*.

    A regular file, or a symlink whose target stays inside the package, is
    returned as that path. The repository checkout's
    ``src/potentials_schema/Potentials.capnp`` symlink may point at the
    repo-root schema and nowhere else. Every other target outside the
    package is refused, so a copied install cannot load ``../../Potentials.capnp``.
    """
    package_dir = Path(package_dir)
    candidate = package_dir / "Potentials.capnp"
    if candidate.is_symlink() or candidate.exists():
        try:
            resolved = candidate.resolve(strict=True)
        except FileNotFoundError as exc:
            raise SchemaPathError(
                "Potentials.capnp is a dangling symlink: {}".format(candidate)
            ) from exc
        if not resolved.is_file():
            raise SchemaPathError(
                "Potentials.capnp is not a file: {}".format(resolved)
            )
        if _within(resolved, package_dir):
            return candidate
        repo_root = _repo_root_if_source_tree(package_dir)
        dev_schema = None if repo_root is None else repo_root / "Potentials.capnp"
        if (
            dev_schema is not None
            and dev_schema.is_file()
            and resolved == dev_schema.resolve()
        ):
            return candidate
        raise SchemaPathError(
            "refusing Potentials.capnp path that escapes the package: {}".format(
                resolved
            )
        )
    repo_root = _repo_root_if_source_tree(package_dir)
    if repo_root is not None:
        dev_schema = repo_root / "Potentials.capnp"
        if dev_schema.is_file() and not dev_schema.is_symlink():
            return dev_schema
    raise SchemaPathError(
        "Potentials.capnp is not inside {}".format(package_dir)
    )


def schema_path() -> Path:
    """Filesystem path of the packaged ``Potentials.capnp``."""
    return resolve_schema_file(_package_dir())


def get_include() -> str:
    """Directory holding ``Potentials.capnp`` for capnp ``-I`` import paths."""
    return str(schema_path().parent)


def pkgconfig_path() -> str:
    """Directory to append to ``PKG_CONFIG_PATH``.

    Exposes the data-only ``potentials-schema`` module whose ``schemafile``
    and ``schemadir`` variables locate the packaged contract::

        pkg-config --variable=schemafile potentials-schema
    """
    return str(_package_dir() / "lib" / "pkgconfig")


def cmake_prefix_path() -> str:
    """Prefix to append to ``CMAKE_PREFIX_PATH``.

    Makes ``find_package(potentials-schema CONFIG REQUIRED)`` resolve and set
    ``POTENTIALS_SCHEMA_FILE`` / ``POTENTIALS_SCHEMA_DIR``.
    """
    return str(_package_dir())


def load():
    """Parse the packaged schema with pycapnp and return the module.

    Requires the ``pycapnp`` extra: ``pip install potentials-schema[pycapnp]``.
    The returned module exposes ``ForceInput``, ``PotentialResult``,
    ``PotentialConfig``, ``NWChemParams``, ``CPMDParams``, and the rest of the
    schema as pycapnp types.
    """
    import capnp

    return capnp.load(str(schema_path()))
