"""python -m unchartable.skin_pack PACK_ID DESTINATION -- export installed resources."""
import argparse
import shutil
from pathlib import Path
from .builtin import load_packaged_skin_pack
from .distribution import browser_loader_root,export_skin_pack

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack')
    parser.add_argument('destination',type=Path)
    parser.add_argument('--browser-runtime',type=Path)
    args=parser.parse_args()
    export_skin_pack(load_packaged_skin_pack(args.pack),args.destination)
    if args.browser_runtime:
        shutil.copytree(browser_loader_root(),args.browser_runtime)

if __name__=='__main__':main()
