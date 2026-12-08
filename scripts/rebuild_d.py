"""Rebuild or check the Scheme D drawings, tables, and comparison booklet."""

import argparse

from r04 import ROOT, load_plan, read_data
from r04_d import comparison_outputs
from r04_d_booklet import booklet
from r04_d_equipment import outputs as equipment_outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the outputs are current")
    check = parser.parse_args().check
    data = read_data("r04-d")
    base = load_plan()
    drawings, preferred, fallback = comparison_outputs(base, data)
    generated = drawings | equipment_outputs(data, preferred, fallback)
    generated["docs/R04-C-D方案对比册.html"] = booklet(base, data, generated)
    stale = []
    for name, content in generated.items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(name)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04-D outputs need rebuilding: " + ", ".join(stale) + "\n")
    print(f"R04-D: {len(generated)} outputs {'checked' if check else 'generated'}")


if __name__ == "__main__":
    main()
