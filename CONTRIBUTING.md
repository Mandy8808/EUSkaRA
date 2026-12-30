# Contributing

Contributions to EUSkaRA are welcome.

## Development setup

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Mandy8808/EUSkaRA.git
cd EUSkaRA
python -m pip install -e ".[test,notebooks]"
```

## Running tests

With Git LFS installed, fetch only the inputs for the regular CI checks.

```bash
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -m "not lfs_archive"
```

See [development](docs/development.md) for offline tests, the full suite
and executable notebooks.

## Pull requests

Before submitting a pull request:

- run the test suite,
- add tests for new numerical functionality when possible,
- document changes to the public API,
- avoid committing generated simulation output.

Executed research notebooks may retain successful outputs and execution counts;
do not erase them to satisfy a test. Static study checks compile their code and
reject saved error outputs without rerunning experiments. The migrated simulation
templates have a separate, intentional unexecuted contract, covered by
`tests/test_simulation_notebooks.py`. Before sharing research results, inspect
their configuration and manifests; passing static checks does not establish
physical convergence.

API changes should follow the [API boundaries and compatibility policy](docs/api-policy.md).
Regenerate `docs/api-inventory.md` with `python scripts/audit_api_surface.py`
when changing definitions, exports or maintained consumers. Record actual
incompatible changes in `docs/migration.md`; a proposed deprecation does not
itself authorize removing an existing interface.
