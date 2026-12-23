"""Annotations do not change the established core input identity or findings."""
from dataclasses import replace

from spice_canonical.canonical_netlist import (
    ExtensionScope, ExtensionTable, Parameter, from_text, from_canonical_text,
)
from netlist_comparison import compare
from netlist_comparison.report import identity


def test_identity_keeps_plain_fixture_and_ignores_annotation_changes():
    base = from_text("R1 out 0 1k\n")
    expected = "8c1afe28fc5f2a5afcb5957e4b88637fca8697ef0ea126da3bf691ec28c0b2f7"
    assert identity(base) == expected
    annotated = base.with_namespace("private.analysis", 73).with_table(
        ExtensionTable("private.analysis", "notes", ("text",), (("uninterpreted",),)))
    annotated = annotated.with_column("private.analysis", "role", table="DEVICE_TABLE",
        scope=ExtensionScope("root", "TOP"), values={"R1": "candidate"})
    assert annotated != base
    assert identity(from_canonical_text(annotated.render())) == expected
    changed = replace(base, top=replace(base.top, devices=(
        replace(base.top.devices[0], parameters=(Parameter("value", "2k"),)),)))
    assert identity(changed) != expected


def test_unknown_namespaces_leave_structural_comparison_findings_unchanged():
    base = from_text("R1 out 0 1k\n")
    annotated = base.with_namespace("private.analysis", 73).with_table(
        ExtensionTable("private.analysis", "notes", ("text",), (("uninterpreted",),)))
    plain = compare(base, base, top_a="TOP", top_b="TOP")
    extended = compare(base, from_canonical_text(annotated.render()), top_a="TOP", top_b="TOP")
    # Runtime timings describe executions, rather than structural conclusions.
    assert {k: v for k, v in plain.items() if k != "metrics"} == {
        k: v for k, v in extended.items() if k != "metrics"}
    assert {k: v for k, v in plain["metrics"].items() if k != "seconds"} == {
        k: v for k, v in extended["metrics"].items() if k != "seconds"}


def test_nonempty_scoped_parameter_assignments_remain_core_identity():
    base = from_text("R1 out 0 1k\n")
    a = from_text(".param gain=1\nR1 out 0 1k\n")
    b = from_text(".param gain=2\nR1 out 0 1k\n")
    assert identity(a) != identity(base)
    assert identity(a) != identity(b)
