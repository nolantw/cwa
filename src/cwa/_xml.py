from lxml import etree

from .exceptions import DataValidationError

type Element = etree._Element  # pyright: ignore[reportPrivateUsage]

CWA_NAMESPACES = ("urn:cwa:gov:tw:cwacommon:0.1", "urn:cwb:gov:tw:cwbcommon:0.1")
CAP_NAMESPACE = "urn:oasis:names:tc:emergency:cap:1.2"


def parse_xml(body: bytes, dataset: str, roots: tuple[str, ...]) -> Element:
    parser = etree.XMLParser(
        resolve_entities=False,
        load_dtd=False,
        no_network=True,
        huge_tree=False,
        recover=False,
        remove_comments=True,
        remove_pis=True,
    )
    try:
        root = etree.fromstring(body, parser=parser)
    except etree.XMLSyntaxError:
        raise DataValidationError(f"{dataset}: invalid XML response.") from None
    if root.getroottree().docinfo.doctype or root.tag not in roots:
        raise DataValidationError(f"{dataset}: unexpected XML document.")
    namespace = etree.QName(root).namespace
    for node in root.iter():
        name = etree.QName(node)
        if name.namespace == namespace:
            node.tag = name.localname
    return root


def optional(node: Element, path: str) -> str | None:
    text = node.findtext(path)
    return text.strip() or None if text is not None else None


def required(node: Element, path: str) -> str:
    text = optional(node, path)
    if text is None:
        raise ValueError(f"Missing XML field {path}.")
    return text
