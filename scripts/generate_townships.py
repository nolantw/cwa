"""Generate the township catalog from the NLSC TOWN_MOI_1140318 archive."""

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from hashlib import file_digest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import shapefile
from pyproj import Transformer
from shapely.geometry import MultiPolygon, Polygon, shape

_COUNTIES = {
    "A": "TAIPEI",
    "B": "TAICHUNG",
    "C": "KEELUNG",
    "D": "TAINAN",
    "E": "KAOHSIUNG",
    "F": "NEW_TAIPEI",
    "G": "YILAN",
    "H": "TAOYUAN",
    "I": "CHIAYI_CITY",
    "J": "HSINCHU_COUNTY",
    "K": "MIAOLI",
    "M": "NANTOU",
    "N": "CHANGHUA",
    "O": "HSINCHU_CITY",
    "P": "YUNLIN",
    "Q": "CHIAYI_COUNTY",
    "T": "PINGTUNG",
    "U": "HUALIEN",
    "V": "TAITUNG",
    "W": "KINMEN",
    "X": "PENGHU",
    "Z": "LIENCHIANG",
}
_SHA256 = "c5dc6c0f9a8cc1aad6758a0a6fb81b203718b37f42c5aa8e684262ca24a7d9dd"
_LAYER = "TOWN_MOI_1140318"


def _text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("Expected a nonempty shapefile text field.")
    return value


def generate(archive: Path) -> str:
    with archive.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != _SHA256:
            raise ValueError(
                "Expected the original NLSC boundary release dated 2025-03-18."
            )
    rows: dict[str, list[tuple[str, str, str, float, float]]] = defaultdict(list)
    transformer = Transformer.from_crs(3824, 4326, always_xy=True)
    with ZipFile(archive) as source:
        reader = shapefile.Reader(
            shp=BytesIO(source.read(f"{_LAYER}.shp")),
            dbf=BytesIO(source.read(f"{_LAYER}.dbf")),
        )
    with reader:
        for record in reader.iterShapeRecords():
            if record.record is None or record.shape is None:
                raise ValueError("Incomplete township geometry record.")
            data = record.record.as_dict()
            county = _COUNTIES[_text(data["COUNTYID"])]
            english = _text(data["TOWNENG"]).rsplit(maxsplit=1)[0]
            identifier = re.sub(r"[^A-Z0-9]+", "_", english.upper()).strip("_")
            geometry = shape(dict(record.shape.__geo_interface__))
            if isinstance(geometry, MultiPolygon):
                polygon = max(geometry.geoms, key=lambda part: part.area)
            elif isinstance(geometry, Polygon):
                polygon = geometry
            else:
                raise ValueError("Expected a polygonal township boundary.")
            point = polygon.representative_point()
            longitude, latitude = transformer.transform(point.x, point.y, errcheck=True)
            rows[county].append(
                (
                    _text(data["TOWNCODE"]),
                    identifier,
                    _text(data["TOWNNAME"]),
                    latitude,
                    longitude,
                )
            )
    if len(rows) != 22 or sum(map(len, rows.values())) != 368:
        raise ValueError("Expected 22 counties and 368 townships.")
    lines = [
        '"""Township namespaces from NLSC boundaries dated 2025-03-18.',
        "",
        "Source: https://data.gov.tw/dataset/7441",
        "License: https://data.gov.tw/license",
        '"""',
        "",
        "from collections.abc import Callable",
        "from typing import TYPE_CHECKING, ClassVar, NamedTuple",
        "",
        "if TYPE_CHECKING:",
        "    from .locations import Township",
        "",
    ]
    for county, townships in sorted(rows.items()):
        lines.extend(("", f"class _{county}(NamedTuple):"))
        identifiers: set[str] = set()
        for _, identifier, _, _, _ in sorted(townships):
            if not identifier.isidentifier() or identifier in identifiers:
                raise ValueError(
                    f"{county}: invalid or duplicate identifier {identifier}"
                )
            identifiers.add(identifier)
            lines.append(f'    {identifier}: "Township"')
    lines.extend(("", "", "class TownshipNamespaces:", "    __slots__ = ()", ""))
    lines.extend(f"    {county}: ClassVar[_{county}]" for county in sorted(rows))
    lines.extend(
        (
            "",
            "",
            "def install_namespaces(",
            '    cls: type["Township"],',
            '    township: Callable[[str, str, str, float, float], "Township"],',
            ') -> tuple["Township", ...]:',
        )
    )
    for county, townships in sorted(rows.items()):
        lines.append(f"    cls.{county} = _{county}(")
        for code, _, name, latitude, longitude in sorted(townships):
            lines.append(
                f"        township({county!r}, {code!r}, {name!r}, {latitude:.6f}, {longitude:.6f}),"
            )
        lines.append("    )")
    lines.append("    return (")
    lines.extend(f"        *cls.{county}," for county in sorted(rows))
    lines.append("    )")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    archive = parser.parse_args().archive
    target = Path(__file__).resolve().parents[1] / "src/cwa/_township_names.py"
    target.write_text(generate(archive), encoding="utf-8")
    subprocess.run(
        [sys.executable, "-m", "ruff", "format", str(target)], check=True, timeout=30
    )
