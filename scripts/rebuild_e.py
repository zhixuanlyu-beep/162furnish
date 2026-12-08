"""Rebuild or check the E island drawings and combined C/D/E booklet."""

import argparse

from r04 import ROOT, load_plan, read_data
from r04_d import comparison_outputs
from r04_d_booklet import booklet
from r04_d_equipment import outputs as equipment_outputs
from r04_e import outputs as island_outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the outputs are current")
    check = parser.parse_args().check
    base = load_plan()
    d_data = read_data("r04-d")
    e_data = read_data("r04-e")
    d_drawings, preferred, fallback = comparison_outputs(base, d_data)
    generated = island_outputs(base, d_data, e_data)
    booklet_sources = d_drawings | equipment_outputs(d_data, preferred, fallback) | generated
    generated["docs/R04-C-D-E方案对比册.html"] = booklet(base, d_data, booklet_sources, e_data)

    stale = []
    for name, content in generated.items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(name)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04-E outputs need rebuilding: " + ", ".join(stale) + "\n")
    print(f"R04-E: {len(generated)} outputs {'checked' if check else 'generated'}")


if __name__ == "__main__":
    main()
