"""Discover skins, export one pack, or export the complete browser skin library."""
import argparse
import shutil
from pathlib import Path
from .registry import SkinRegistry
from .distribution import browser_loader_root, export_skin_pack, export_skin_library


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack',nargs='?')
    parser.add_argument('destination',nargs='?',type=Path)
    parser.add_argument('--search-url',action='append',default=[])
    parser.add_argument('--list',action='store_true')
    parser.add_argument('--library',type=Path,help='Export bundled skins, catalogue and matching browser modules')
    parser.add_argument('--browser-runtime',type=Path,help='Copy only browser modules (use --library for automatic bundled discovery)')
    args=parser.parse_args()
    registry=SkinRegistry(args.search_url)
    if args.list:
        for entry in registry.discover():print(f'{entry.id}\t{entry.source}\t{entry.location}')
    elif args.library:
        export_skin_library(args.library)
    else:
        if not args.pack or not args.destination:parser.error('pack and destination are required unless --list or --library is used')
        export_skin_pack(registry.load(args.pack),args.destination)
    if args.browser_runtime:shutil.copytree(browser_loader_root(),args.browser_runtime)

if __name__=='__main__':main()
