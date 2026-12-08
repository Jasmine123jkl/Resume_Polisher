#!/usr/bin/env python3
"""Index DrawingML pictures in the Word body or extract one embedded media member.

Media with no resolved DrawingML placement in the body, including legacy VML
pictures, is listed as unplaced.
"""

import argparse
import json
import posixpath
import stat
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote
from zipfile import BadZipFile, ZipFile


DOCUMENT = "word/document.xml"
RELATIONSHIPS = "word/_rels/document.xml.rels"
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WORD_STRICT = "{http://purl.oclc.org/ooxml/wordprocessingml/main}"
DRAWING_URIS = ("http://schemas.openxmlformats.org/drawingml/2006/",
                "http://purl.oclc.org/ooxml/drawingml/")
REL_URIS = ("http://schemas.openxmlformats.org/officeDocument/2006/relationships",
            "http://purl.oclc.org/ooxml/officeDocument/relationships")
COMPAT = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
SVG_BLIP = "{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip"


def drawing_tags(part, *names):
    return {f"{{{uri}{part}}}{name}" for uri in DRAWING_URIS for name in names}


PARAGRAPHS = {WORD + "p", WORD_STRICT + "p"}
DRAWINGS = drawing_tags("wordprocessingDrawing", "inline", "anchor")
PROPERTIES = drawing_tags("wordprocessingDrawing", "docPr")
PICTURES = drawing_tags("picture", "pic")
PICTURE_PROPERTIES = drawing_tags("picture", "cNvPr")
BLIPS = drawing_tags("main", "blip") | {SVG_BLIP}


def walk(element, boundaries=()):
    """Yield nodes in document order and use one branch of AlternateContent."""
    yield element
    if element.tag in boundaries:
        return
    if element.tag == COMPAT + "AlternateContent":
        branch = element.find(COMPAT + "Choice")
        if branch is None:
            branch = element.find(COMPAT + "Fallback")
        if branch is not None:
            yield from walk(branch, boundaries)
        return
    for child in element:
        yield from walk(child, boundaries)


def is_media_member(name):
    return (name.startswith("word/media/") and "\\" not in name and "\x00" not in name
            and all(part not in {"", ".", ".."} for part in name.split("/")))


def media_relationships(archive):
    if RELATIONSHIPS not in archive.namelist():
        return {}
    root = ET.fromstring(archive.read(RELATIONSHIPS))
    relationships = {}
    for item in root:
        target = item.get("Target")
        if (not target or item.get("TargetMode") == "External"
                or not item.get("Type", "").endswith("/image")):
            continue
        target = unquote(target)
        member = target.lstrip("/") if target.startswith("/") else posixpath.join("word", target)
        member = posixpath.normpath(member)
        if is_media_member(member):
            relationships[item.get("Id")] = member
    return relationships


def drawing_images(drawing):
    nodes = [node for child in drawing for node in walk(child, PARAGRAPHS | DRAWINGS)]
    blips = [node for node in nodes if node.tag in BLIPS]
    pictures = [node for node in nodes if node.tag in PICTURES]
    properties_by_blip = {}
    for picture in pictures:
        picture_nodes = [
            node for child in picture
            for node in walk(child, PARAGRAPHS | DRAWINGS | PICTURES)
        ]
        properties = next((node for node in picture_nodes if node.tag in PICTURE_PROPERTIES), None)
        for node in picture_nodes:
            if node.tag in BLIPS:
                properties_by_blip[node] = properties

    standalone = (len(pictures) == 1 and all(blip in properties_by_blip for blip in blips)
                  or not pictures and len(blips) == 1)
    anchor_properties = next((node for node in nodes if node.tag in PROPERTIES), None)
    for blip in blips:
        relation = next(
            (blip.get(f"{{{uri}}}{kind}")
             for kind in ("embed", "link") for uri in REL_URIS
             if blip.get(f"{{{uri}}}{kind}")),
            None,
        )
        property_sources = (properties_by_blip.get(blip), anchor_properties if standalone else None)
        metadata = tuple(
            next((node.get(key) for node in property_sources if node is not None and node.get(key)), None)
            for key in ("name", "descr", "title")
        )
        yield relation, *metadata


def neighboring_texts(paragraphs):
    neighbors = []
    last_text = None
    for _, paragraph_text in paragraphs:
        neighbors.append(last_text)
        if paragraph_text:
            last_text = paragraph_text
    return neighbors


def list_images(archive):
    root = ET.fromstring(archive.read(DOCUMENT))
    namespace = root.tag.split("}")[0] + "}"
    body = root.find(namespace + "body")
    if body is None:
        raise ValueError("Word document has no body")
    media = {
        info.filename for info in archive.infolist()
        if is_media_member(info.filename) and not stat.S_ISLNK(info.external_attr >> 16)
    }
    relationships = media_relationships(archive)
    paragraphs = []
    for paragraph in walk(body):
        if paragraph.tag in PARAGRAPHS:
            nodes = [
                node for child in paragraph
                for node in walk(child, PARAGRAPHS | DRAWINGS)
            ]
            text = "".join(node.text or "" for node in nodes if node.tag == namespace + "t")
            paragraphs.append((nodes, text.strip()))
    before = neighboring_texts(paragraphs)
    after = list(reversed(neighboring_texts(reversed(paragraphs))))

    results = []
    seen = {}
    for index, (nodes, paragraph_text) in enumerate(paragraphs):
        for drawing in (node for node in nodes if node.tag in DRAWINGS):
            for relation, name, alt_text, title in drawing_images(drawing):
                member = relationships.get(relation)
                row = {
                    "status": "placed" if member in media else "unresolved",
                    "paragraph": index + 1,
                    "paragraph_text": paragraph_text,
                    "previous_text": before[index],
                    "next_text": after[index],
                    "picture_name": name,
                    "alt_text": alt_text,
                    "title": title,
                    "member": member,
                    "relationship_id": relation,
                }
                if member in media:
                    first = seen.setdefault(member, len(results) + 1)
                    if first != len(results) + 1:
                        row["same_member_as"] = first
                results.append(row)
    results.extend(
        {"status": "unplaced", "member": member} for member in sorted(media - seen.keys())
    )
    return results


def extract_image(archive, member, output):
    if not is_media_member(member):
        raise ValueError("choose an exact member under word/media/")
    entries = [info for info in archive.infolist() if info.filename == member]
    if len(entries) != 1 or stat.S_ISLNK(entries[0].external_attr >> 16):
        raise ValueError("media member is missing, ambiguous, or a symbolic link")
    data = archive.read(entries[0])
    with output.open("xb") as destination:
        destination.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Word .docx file")
    parser.add_argument("--extract", metavar="MEDIA_MEMBER", help="exact member from the JSON index")
    parser.add_argument("--output", type=Path, help="new file for the extracted member")
    args = parser.parse_args()
    if (args.extract is None) != (args.output is None):
        parser.error("--extract and --output must be specified together")
    try:
        with ZipFile(args.source) as archive:
            if args.extract is not None:
                extract_image(archive, args.extract, args.output)
            else:
                print(json.dumps(list_images(archive), ensure_ascii=False, indent=2))
    except (BadZipFile, ET.ParseError, KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
