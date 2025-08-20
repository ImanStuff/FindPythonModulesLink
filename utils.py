import sys
import requests
from bs4 import BeautifulSoup, Tag as SoupTag
from packaging.tags import sys_tags, Tag
from packaging.version import parse as parse_version, Version
from packaging.utils import parse_wheel_filename, InvalidWheelFilename
from typing import List, Tuple, Dict, Optional, Set
from dataclasses import dataclass

@dataclass
class PackageFile:
    """A dataclass to represent a package file found on PyPI."""
    filename: str
    url: str
    version: Optional[Version] = None
    tags: Optional[Set[Tag]] = None

    @classmethod
    def from_link(cls, link_tag: SoupTag) -> 'PackageFile':
        """Create a PackageFile instance from a BeautifulSoup anchor tag."""
        filename = link_tag.text
        url = link_tag.get('href')
        instance = cls(filename=filename, url=url)

        if filename.endswith(".whl"):
            try:
                name, version, build, tags = parse_wheel_filename(filename)
                instance.version = version
                instance.tags = tags
            except InvalidWheelFilename as e:
                print(f"Could not parse wheel filename: {filename}. Error: {e}")

        return instance

def get_system_compatible_tags() -> List[Tag]:
    return list(sys_tags())

def get_available_packages(package_name: str) -> List[PackageFile]:
    """
    Retruns None, if it faces error; otherwise a list of dictionaries.
    Each dictionary has package "filename" and package "url"
    """
    normalized_name = package_name.lower().replace("_", "-")
    url = f"https://pypi.org/simple/{normalized_name}/"
    
    print(f"Fetching package list from: {url}")
    response = requests.get(url)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.text, 'html.parser')
    packages = [PackageFile.from_link(link) for link in soup.find_all('a')]
    return [p for p in packages if p.filename]


def find_best_wheel(
        system_tags: List[Tag],
        available_packages: List[PackageFile]
    ) -> Optional[PackageFile]:
    
    for system_tag in system_tags:
        compatible_wheels = []
        for package in available_packages:
            # We only care about wheels with parsable tags and versions
            if not package.tags or not package.version:
                continue

            if system_tag in package.tags:
                compatible_wheels.append(package)
        
        if compatible_wheels:
            # If we found wheels for this tag, sort them by version and return the best one
            compatible_wheels.sort(key=lambda p: p.version, reverse=True)
            best_match = compatible_wheels[0]
            print(f"Found best match for tag '{system_tag}': {best_match.filename}")
            return best_match
            
    # If no compatible wheels were found after checking all tags
    return None


def find_source_distribution(available_packages: List[PackageFile]) -> Optional[PackageFile]:
    """Finds the first source distribution (.tar.gz or .zip) in the list."""
    for package in available_packages:
        if package.filename.endswith(('.tar.gz', '.zip')):
            return package
    return None


def run(module_name: str):
    my_tags = get_system_compatible_tags()
    print("--- Your System's Compatible Tags (Ordered by Preference) ---")
    for i, t in enumerate(my_tags[:10]):
        print(f"{i+1:2d}. {t}")
    if len(my_tags) > 10:
        print("     ...")
    print("-" * 50)

    packages_on_pypi = get_available_packages(module_name)
    if not packages_on_pypi:
        sys.exit(1)

    print(f"\nFound {len(packages_on_pypi)} available files for '{module_name}'.")
    print("-" * 50)

    version, package = find_best_wheel(my_tags, packages_on_pypi)

    
    if package:
        print(f"\n✅ Best Compatible Wheel Found version {version}:")
        print(f"   Filename: {package['filename']}")
        print(f"   URL: {package['url']}")
    else:
        print("\n❌ No compatible wheel (.whl) found for your system.")
        sdist = find_source_distribution(packages_on_pypi)
        if sdist:
            print("\n✅ However, a source distribution (sdist) is available.")
            print("   This would need to be compiled on your machine during installation.")
            print(f"   Filename: {sdist['filename']}")
            print(f"   URL: {sdist['url']}")
        else:
            print("   No source distribution was found either.")