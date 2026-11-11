import inspect_viz
import pytest
from inspect_viz._core import _options, component
from inspect_viz._core._options import options_context


@pytest.fixture(autouse=True)
def default_options(monkeypatch: pytest.MonkeyPatch) -> None:
    # start every test from "auto" and undo any change made to the shared options
    monkeypatch.setattr(_options, "options", _options.options)
    monkeypatch.setattr(_options.options, "output_format", "auto")


def rendered_output_format() -> str:
    # the options object that Component._repr_mimebundle_ reads; looked up via
    # vars() because component.py does not re-export `options` (strict mypy)
    return str(vars(component)["options"].output_format)


def test_options_context_overrides_inside_block() -> None:
    with options_context(output_format="png"):
        assert rendered_output_format() == "png"
        assert inspect_viz.options.output_format == "png"


def test_options_context_restores_after_block() -> None:
    with options_context(output_format="png"):
        pass
    assert rendered_output_format() == "auto"
    assert inspect_viz.options.output_format == "auto"


def test_options_context_restores_after_exception() -> None:
    with pytest.raises(RuntimeError):
        with options_context(output_format="png"):
            raise RuntimeError("boom")
    assert rendered_output_format() == "auto"
    assert inspect_viz.options.output_format == "auto"


def test_options_context_applies_after_earlier_use() -> None:
    with options_context(output_format="png"):
        pass
    with options_context(output_format="js+png"):
        assert rendered_output_format() == "js+png"
    assert rendered_output_format() == "auto"
