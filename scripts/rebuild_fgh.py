"""Rebuild or check the east-kitchen F/G/H series."""

import argparse

from r04 import ROOT, read_data
from r04_fgh import outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the outputs are current")
    check = parser.parse_args().check
    variants = [read_data(f"r04-{letter}") for letter in "fgh"]
    generated = outputs(read_data("r04-source"), variants)
    stale = []
    for name, content in generated.items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(name)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    if stale:
        parser.exit(1, "R04-F/G/H outputs need rebuilding: " + ", ".join(stale) + "\n")
    print(f"R04-F/G/H: {len(generated)} outputs {'checked' if check else 'generated'}")


if __name__ == "__main__":
    main()
