"""Regression tests: bare {for} loops over client state must be
reactive — the SSR output has to carry a data-if-condition wrapper
holding the raw PSX loop source so the JS runtime can re-expand the
list when the iterable state changes (same mechanism as {if}).
"""
import sys
sys.path.insert(0, './.nextpy_framework')

from nextpy.psx.core.runtime import process_python_logic


def _ctx(**kwargs):
    ctx = {"_component_id": "psx_test"}
    ctx.update(kwargs)
    return ctx


def test_bare_for_loop_is_wrapped_in_conditional_span():
    psx = '<ul>{for item in items:\n<li>{item}</li>\n}</ul>'
    out = process_python_logic(psx, _ctx(items=["a", "b"]))
    assert 'data-if-condition="items"' in out
    assert 'data-if-true="{for item in items:' in out
    assert 'data-component-id="psx_test"' in out
    # SSR still renders the items inside the wrapper
    assert out.count("<li>") == 2


def test_for_loop_over_empty_list_renders_empty_wrapper():
    psx = '<ul>{for item in items:\n<li>{item}</li>\n}</ul>'
    out = process_python_logic(psx, _ctx(items=[]))
    assert 'data-if-condition="items"' in out
    assert "<li>" not in out


def test_for_loop_with_if_inside_stays_ssr_only():
    # The client-side evaluator cannot re-run {if} blocks, so loops
    # containing conditionals must NOT get the reactive wrapper.
    psx = '{for item in items:\n<li>{item}</li>\n{if item: <b>x</b>}\n}'
    out = process_python_logic(psx, _ctx(items=["a"]))
    assert 'data-if-condition="items"' not in out
    assert "<li>" in out


def test_for_loop_with_component_tag_stays_ssr_only():
    psx = '{for item in items:\n<Motion>{item}</Motion>\n}'
    out = process_python_logic(psx, _ctx(items=["a"]))
    assert 'data-if-condition="items"' not in out
