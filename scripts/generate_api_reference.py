"""Render localized reference pages from the installed source layout."""

import json
from pathlib import Path
from re import sub

from griffe import (
    Alias,
    Attribute,
    Class,
    DocstringSectionExamples,
    DocstringSectionParameters,
    DocstringSectionRaises,
    DocstringSectionReturns,
    DocstringSectionText,
    Expr,
    ExprSubscript,
    ExprTuple,
    Function,
    Module,
    Object,
    Parser,
    TypeAlias,
    load,
)

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "docs" / "content"
OUT = CONTENT / "reference"
RESOURCES = (
    "weather",
    "forecast",
    "stations",
    "observations",
    "earthquakes",
    "alerts",
    "typhoons",
    "tsunamis",
    "marine",
    "astronomy",
    "health",
    "climate",
    "datasets",
)


def resolve(symbol: Object | Alias) -> Object:
    return symbol.final_target if isinstance(symbol, Alias) else symbol


def heading(symbol_id: str) -> str:
    return f"## `{symbol_id.removeprefix('cwa.')}`"


def signatures(function: Function, name: str) -> tuple[str, ...]:
    return tuple(sig.signature(name=name) for sig in function.overloads or [function])


def code(lines: list[str]) -> str:
    return "\n".join(("```python", *lines, "```"))


def class_members(cls: Class) -> dict[str, Object]:
    return {
        name: resolve(member)
        for name, member in cls.members.items()
        if not name.startswith("_")
    }


def exported_names(module: Module) -> list[str]:
    return sorted(str(name) for name in module.exports or ())


def inventory(package: Module) -> dict[str, dict[str, Object]]:
    root = {
        name: resolve(package[name])
        for name in exported_names(package)
        if name not in RESOURCES
    }
    pages: dict[str, dict[str, Object]] = {}
    for resource in RESOURCES:
        module = resolve(package[resource])
        if not isinstance(module, Module):
            raise TypeError(f"{resource} must be a module")
        entries: dict[str, Object] = {}
        exported = exported_names(module)
        exported.sort(key=lambda name: not isinstance(resolve(module[name]), Function))
        for name in exported:
            symbol = resolve(module[name])
            key = f"cwa.{name}" if name in root else f"cwa.{resource}.{name}"
            entries[key] = symbol
            root.pop(name, None)
        pages[resource] = entries
    pages["locations"] = {
        f"cwa.{name}": root.pop(name) for name in ("Township", "County", "Coordinates")
    }
    pages["clients"] = {f"cwa.{name}": root.pop(name) for name in ("CWA", "AsyncCWA")}
    pages["results"] = {f"cwa.{name}": obj for name, obj in root.items()}
    return pages


def traits(symbol: Object) -> list[str]:
    if isinstance(symbol, Function):
        prefix = "async def " if "async" in symbol.labels else "def "
        return [prefix + signature for signature in signatures(symbol, symbol.name)]
    if isinstance(symbol, Attribute):
        return [f"{symbol.name}: {symbol.annotation}"] if symbol.annotation else []
    if isinstance(symbol, TypeAlias):
        return [f"type {symbol.name} = {symbol.value}"]
    if isinstance(symbol, Class):
        members = class_members(symbol)
        lines: list[str] = []
        if symbol.name in {"CWA", "AsyncCWA", "Coordinates", "Dataset"}:
            lines.append(symbol.signature())
        for field in members.values():
            if isinstance(field, Attribute) and field.annotation:
                lines.append(f"{field.name}: {field.annotation}")
        if not lines:
            lines.append(f"class {symbol.name}")
        return lines
    return []


def documentation(
    symbol_id: str, symbol: Object, translations: dict[str, str] | None
) -> str:
    if translations is not None:
        translated = translations.pop(symbol_id)
        if not translated.strip():
            raise ValueError(f"Missing Traditional Chinese description for {symbol_id}")
        return translated
    if not symbol.docstring:
        return ""
    rendered: list[str] = []
    for section in symbol.docstring.parse(Parser.google):
        if isinstance(section, DocstringSectionText):
            rendered.append(section.value)
        elif isinstance(section, DocstringSectionParameters):
            params = [f"- `{item.name}` — {item.description}" for item in section.value]
            rendered.append("\n".join(("**Parameters**", "", *params)))
        elif isinstance(section, DocstringSectionReturns):
            rendered.append(
                "**Returns**\n\n" + " ".join(item.description for item in section.value)
            )
        elif isinstance(section, DocstringSectionRaises):
            raises = [
                f"- `{item.annotation}` — {item.description}" for item in section.value
            ]
            rendered.append("\n".join(("**Raises**", "", *raises)))
        elif isinstance(section, DocstringSectionExamples):
            rendered.extend(
                code(value.splitlines()) if kind.value == "examples" else value
                for kind, value in section.value
            )
    return "\n\n".join(rendered)


def public_annotations(package: Module, lines: list[str]) -> list[str]:
    aliases = (
        "_transport._Scalar",
        "_forecast_dataset._SourceTime",
        "_forecast_dataset._Number",
    )
    replacements: dict[str, str] = {}
    for path in aliases:
        alias = package.modules_collection[f"cwa.{path}"]
        if not isinstance(alias, TypeAlias):
            raise TypeError(f"Expected type alias at cwa.{path}")
        value = alias.value
        if isinstance(value, ExprSubscript) and isinstance(value.slice, ExprTuple):
            value = value.slice.elements[0]
        replacements[alias.name] = (
            str(value).replace("StrictInt", "int").replace("StrictFloat", "float")
        )
    return [
        sub(
            r"\b_[A-Za-z][A-Za-z0-9_]*\b",
            lambda match: replacements.get(match[0], match[0]),
            line,
        )
        for line in lines
    ]


def render_symbol(
    package: Module, symbol_id: str, symbol: Object, translations: dict[str, str] | None
) -> str:
    sections = [heading(symbol_id)]
    if lines := traits(symbol):
        sections.append(code(public_annotations(package, lines)))
    sections.append(documentation(symbol_id, symbol, translations))
    if isinstance(symbol, Class):
        for name, member in class_members(symbol).items():
            if not isinstance(member, Function):
                continue
            notes = documentation(f"{symbol_id}.{name}", member, translations)
            sections.extend(
                (f"### `{symbol.name}.{name}`", code(traits(member)), notes)
            )
    return "\n\n".join(section for section in sections if section)


def client_signatures(package: Module, resource: str, name: str) -> list[str]:
    lines: list[str] = []
    for binding, client in (("client", "CWA"), ("async_client", "AsyncCWA")):
        attribute = resolve(package[client][resource])
        if not isinstance(attribute, Attribute) or not isinstance(
            attribute.value, Expr
        ):
            raise TypeError(f"Missing {client}.{resource} resource")
        resource_class = package.modules_collection[attribute.value.canonical_path]
        method = resolve(resource_class[name])
        if not isinstance(method, Function):
            raise TypeError(f"Missing {resource}.{name} method")
        method_signatures = signatures(method, f"{binding}.{resource}.{name}")
        lines.extend(
            ("await " if binding == "async_client" else "") + item
            for item in method_signatures
        )
    return lines


def render_page(
    package: Module,
    page: str,
    title: str,
    symbols: dict[str, Object],
    translations: dict[str, str] | None,
) -> str:
    sections = [f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\n---"]
    for key, obj in symbols.items():
        sections.append(render_symbol(package, key, obj, translations))
        if page in RESOURCES and isinstance(obj, Function):
            sections.append(code(client_signatures(package, page, obj.name)))
    return "\n\n".join(sections) + "\n"


def main() -> None:
    package = load("cwa", search_paths=[ROOT / "src"], allow_inspection=False)
    if not isinstance(package, Module):
        raise TypeError("Expected the cwa module")
    pages = inventory(package)
    locales = json.loads(
        (ROOT / "docs" / "reference-translations.json").read_text("utf-8")
    )
    chinese: dict[str, str] = locales["symbols"]
    titles: dict[str, list[str]] = locales["pages"]
    if set(pages) != set(titles):
        raise ValueError("Reference page titles must match the public API groups.")
    files: dict[str, str] = {}
    for suffix, prefix, index_title, index in (
        ("", "", "API 參考", 0),
        (".en", "/en", "API reference", 1),
    ):
        links = [
            f"- [{labels[index]}]({prefix}/reference/{name})"
            for name, labels in titles.items()
        ]
        files[f"index{suffix}.mdx"] = "\n".join(
            ("---", f"title: {index_title}", "---", "", *links, "")
        )
    for name, symbols in pages.items():
        zh, en = titles[name]
        files[f"{name}.mdx"] = render_page(package, name, zh, symbols, chinese)
        files[f"{name}.en.mdx"] = render_page(package, name, en, symbols, None)
    if chinese:
        raise ValueError(
            f"Translations without public symbols: {', '.join(sorted(chinese))}"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    for previous in OUT.glob("*.mdx"):
        if previous.name not in files:
            previous.unlink()
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
