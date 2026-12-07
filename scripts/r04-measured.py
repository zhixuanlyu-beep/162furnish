"""Generate or check the Scheme C furniture and detail sheets."""

import argparse

from r04 import load_plan, write_outputs
from r04_measured import outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check whether the drawings are current")
    write_outputs(parser, parser.parse_args().check, outputs(load_plan()))
