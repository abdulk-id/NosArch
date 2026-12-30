"""The engine's step, kind and module lists agree with each other."""

import pkgutil

import nosarch.engine.changes
import nosarch.engine.steps


def test_every_engine_step_and_kind_is_wired_up() -> None:
    """A declaration decorator whose kind no step diffs never reaches `on_change`."""
    diffed: set[str] = {kind for kinds in nosarch.engine.steps.KINDS.values() for kind in kinds}
    assert diffed == set(nosarch.engine.changes.KINDS)
    assert set(nosarch.engine.steps.KINDS) <= set(nosarch.engine.steps.STEPS)
    modules: set[str] = {info.name for info in pkgutil.iter_modules(nosarch.engine.steps.__path__)}
    assert modules == set(nosarch.engine.steps.STEPS)
