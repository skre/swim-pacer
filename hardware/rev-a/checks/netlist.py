# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Netlist helper for the schematic checks.

Exports the root schematic once per test run with kicad-cli (KiCad XML
netlist into build/netlist.xml) and answers questions about it.

Net names are normalised: KiCad prefixes sheet-local and hierarchical nets
with the sheet path ("/power/VBAT"); the helper strips that path so that
refs("VBAT") works whether a net is global, hierarchical or local. Two
different nets that normalise to the same name raise an error instead of
being merged silently.
"""
from __future__ import annotations  # KiCad bundles Python 3.9

import functools
import pathlib
import re
import subprocess
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT_SCH = PROJECT / "swim-pacer-rev-a.kicad_sch"
NETLIST = PROJECT / "build" / "netlist.xml"
KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

# leading sheet path such as "/power/" (segments without parentheses, so the
# slash inside an unnamed net like "Net-(U3-TS/CTRL)" is left alone)
_SHEET_PATH = re.compile(r"^(?:/[^/()]+)*/")


def normalise(name: str) -> str:
    return _SHEET_PATH.sub("", name)


@functools.lru_cache(maxsize=None)
def _parse():
    NETLIST.parent.mkdir(exist_ok=True)
    res = subprocess.run(
        [KCLI, "sch", "export", "netlist", "--format", "kicadxml",
         "-o", str(NETLIST), str(ROOT_SCH)],
        capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"kicad-cli netlist export failed (exit {res.returncode}):\n"
            f"{res.stderr.strip() or res.stdout.strip()}")
    tree = ET.parse(NETLIST).getroot()
    nets, raw_of = {}, {}
    for net in tree.iter("net"):
        raw = net.get("name")
        name = normalise(raw)
        if name in raw_of and raw_of[name] != raw:
            raise ValueError(f"nets {raw_of[name]!r} and {raw!r} both normalise to {name!r}")
        raw_of[name] = raw
        nets[name] = {(n.get("ref"), n.get("pin")) for n in net.iter("node")}
    comps, attrs = {}, {}
    for comp in tree.iter("comp"):
        attrs[comp.get("ref")] = {p.get("name") for p in comp.findall("property")
                                  if p.get("name") in _ATTRIBUTES}
        fields = {f.get("name"): (f.text or "") for f in comp.iter("field")}
        fields["Value"] = comp.findtext("value", "")
        fields["Footprint"] = comp.findtext("footprint", "")
        src = comp.find("libsource")
        fields["LibId"] = f"{src.get('lib')}:{src.get('part')}" if src is not None else ""
        comps[comp.get("ref")] = fields
    return nets, comps, attrs


# symbol attributes KiCad writes as value-less <property> elements
_ATTRIBUTES = {"dnp", "exclude_from_bom", "exclude_from_board", "exclude_from_pos_files",
               "exclude_from_sim"}


def components() -> set[str]:
    """References of all components in the netlist."""
    return set(_parse()[1])


def attributes(ref: str) -> set[str]:
    """Set attributes of `ref`: subset of dnp, exclude_from_bom, exclude_from_board,
    exclude_from_pos_files, exclude_from_sim."""
    return set(_parse()[2][ref])


def load() -> dict[str, set[tuple[str, str]]]:
    """Net name -> set of (ref, pin)."""
    return {k: set(v) for k, v in _parse()[0].items()}


def refs(net: str) -> set[str]:
    """References of all parts with a pin on `net` (empty set if no such net)."""
    return {ref for ref, _ in _parse()[0].get(net, ())}


def nets_of(ref: str) -> set[str]:
    """Names of all nets that part `ref` touches."""
    return {name for name, nodes in _parse()[0].items() if any(r == ref for r, _ in nodes)}


def net_of(ref: str, pin: str) -> str | None:
    """Name of the net on pin `pin` of `ref`, or None if the pin is unconnected/absent."""
    for name, nodes in _parse()[0].items():
        if (ref, pin) in nodes:
            return name
    return None


def fields(ref: str) -> dict[str, str]:
    """All fields of `ref` (Value, Footprint, LCSC, ...)."""
    return dict(_parse()[1][ref])


def value(ref: str) -> str:
    return _parse()[1][ref]["Value"]


_SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "": 1.0,
       "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}


def ohms(ref: str) -> float:
    """Resistance of resistor `ref` from its Value ("200k", "1M", "4k7", "510")."""
    m = re.fullmatch(r"\s*(\d+)(?:([.,]\d+)|([pnuµmkKMG])(\d*))?\s*([pnuµmkKMG]?)\s*(?:Ω|R|ohm)?\s*",
                     value(ref))
    if not m:
        raise ValueError(f"{ref}: cannot read value {value(ref)!r}")
    whole, frac, infix, infix_digits, suffix = m.groups()
    if infix:  # 4k7 style
        return float(f"{whole}.{infix_digits or 0}") * _SI[infix]
    return float(whole + (frac or "").replace(",", ".")) * _SI[suffix]
