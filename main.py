import argparse
import sys
from typing import List

import requests
from packaging.tags import Tag

from utils import (
    get_system_compatible_tags,
    get_available_packages,
    find_best_wheel,
    find_source_distribution,
    PackageFile
)


def _print0(tags: List[Tag]):
    """Prints the top system-compatible tags."""
    print("--- Your System's Compatible Tags (Top 10) ---")
    for i, t in enumerate(tags[:10]):
        print(f"{i+1:2d}. {t}")
    if len(tags) > 10:
        print("     ...")
    print("-" * 50)


def _print_results(package_name: str, best_wheel: PackageFile, sdist: PackageFile):
    """Prints the final results to the user."""
    print("-" * 50)
    if best_wheel:
        print(f"\n✅ Best Compatible Wheel Found for '{package_name}':")
        print(f"   Version:  {best_wheel.version}")
        print(f"   Filename: {best_wheel.filename}")
        print(f"   URL: {best_wheel.url}")
    else:
        print(f"\n❌ No compatible wheel (.whl) found for '{package_name}' on your system.")
        if sdist:
            print("\n✅ However, a source distribution (sdist) is available:")
            print("   (This would need to be compiled on your machine during installation)")
            print(f"   Filename: {sdist.filename}")
            print(f"   URL: {sdist.url}")
        else:
            print("   No source distribution was found either.")


def main():
    parser = argparse.ArgumentParser(
        description="Find the best compatible Python wheel for your system from PyPI."
    )
    parser.add_argument(
        "package_name",
        help="The name of the package to check (e.g., 'numpy', 'requests')."
    )
    args = parser.parse_args()
    my_tags = get_system_compatible_tags()
    _print0(my_tags)

    try:
        packages_on_pypi = get_available_packages(args.package_name)
    except requests.exceptions.RequestException as e:
        print(f"Failed to fetch package data: {e}")
        sys.exit(1)

    if not packages_on_pypi:
        print(f"No files found for package '{args.package_name}'. Is it spelled correctly?")
        sys.exit(1)

    print(f"Found {len(packages_on_pypi)} available files for '{args.package_name}'.")

    best_wheel = find_best_wheel(my_tags, packages_on_pypi)
    sdist = find_source_distribution(packages_on_pypi)
    
    _print_results(args.package_name, best_wheel, sdist)


if __name__ == "__main__":
    main()