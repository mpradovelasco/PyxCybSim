"""Validate and reconstruct MathJax geometry before using QtSvg in the worker."""
from __future__ import annotations

import math
import re
import struct
import zlib
from dataclasses import dataclass
from xml.etree import ElementTree as ET

from .assistant_math import MAX_DIMENSION, MAX_IMAGE_BYTES, MAX_SVG_BYTES

MAX_NODES = 1800
MAX_DEPTH = 48
MAX_PATH_TOKENS = 36_000
MAX_COORDINATE = 1_000_000
MAX_EFFECTIVE_SCALE = 64
NS = "{http://www.w3.org/2000/svg}"
NUMBER = r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]{1,3})?"
NUMBER_RE = re.compile(NUMBER)
PATH_COMMANDS = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, Z=0)
PATH_GROUP = re.compile(r"([MLHVCSQTZmlhvcsqtz])([^MLHVCSQTZmlhvcsqtz]*)")
TRANSFORM = re.compile(r"(translate|scale)\(([^()]*)\)")
SEPARATORS = re.compile(r"[ \t\r\n,]*")
METADATA = {
    "data-mml-node", "data-mjx-texclass", "data-latex", "data-c", "data-bgcolor", "data-frame-styles",
}
ELEMENT_ATTRS = {
    "g": {"transform", "fill", "stroke", "stroke-width"},
    "path": {"transform", "d"},
    "rect": {"x", "y", "width", "height", "fill", "stroke-width"},
    "svg": {"viewBox", "x", "y", "width", "height", "style", "role", "focusable"},
}


class SvgError(ValueError):
    """The vector result is outside the accepted shape vocabulary."""


class RasterLimit(SvgError):
    """Geometry or path work exceeds the image budget."""


class MissingGlyph(SvgError):
    """MathJax would use a host-dependent text glyph."""


@dataclass(frozen=True)
class Picture:
    svg: bytes
    width: int
    height: int
    descent: float

    @property
    def cost(self):
        return self.width * self.height * 4


def numbers(value, *, maximum):
    result = []
    last = 0
    for token in NUMBER_RE.finditer(value):
        if not SEPARATORS.fullmatch(value[last:token.start()]):
            raise SvgError("unexpected geometry token")
        number = float(token[0])
        if not math.isfinite(number) or abs(number) > MAX_COORDINATE or len(result) >= maximum:
            raise RasterLimit("geometry bounds")
        result.append(number)
        last = token.end()
    if not SEPARATORS.fullmatch(value[last:]):
        raise SvgError("unexpected geometry suffix")
    return result


def finite_length(value, *, ex=False):
    if ex and value.endswith("ex"):
        value = value[:-2]
    if not NUMBER_RE.fullmatch(value):
        raise SvgError("expected a numeric SVG length")
    return numbers(value, maximum=1)[0]


def check_transform(value, scale, offset):
    last = 0
    count = 0
    for match in TRANSFORM.finditer(value):
        if not SEPARATORS.fullmatch(value[last:match.start()]):
            raise SvgError("unsupported transform")
        operands = numbers(match[2], maximum=2)
        if not 1 <= len(operands) <= 2 or (match[1] == "scale" and any(abs(x) > 64 or not x for x in operands)):
            raise SvgError("invalid transform operands")
        magnitude = max(map(abs, operands))
        if match[1] == "scale":
            scale *= magnitude
        else:
            offset += scale * magnitude
        if scale > MAX_EFFECTIVE_SCALE or offset > MAX_COORDINATE:
            raise RasterLimit("composed transform bound")
        last = match.end()
        count += 1
    if not 1 <= count <= 4 or not SEPARATORS.fullmatch(value[last:]):
        raise SvgError("invalid transform list")
    return scale, offset


def check_viewport(element, scale, offset):
    box = numbers(element.get("viewBox", ""), maximum=4)
    if len(box) != 4 or min(box[2:]) <= 0:
        raise SvgError("invalid viewport")
    width = finite_length(element.get("width", ""))
    height = finite_length(element.get("height", ""))
    if min(width, height) <= 0:
        raise SvgError("invalid viewport size")
    zoom = max(width / box[2], height / box[3])
    origin = max(abs(finite_length(element.get(axis, "0"))) for axis in ("x", "y"))
    offset += scale * (origin + max(width, height) + zoom * max(map(abs, box[:2])))
    scale *= zoom
    if scale > MAX_EFFECTIVE_SCALE or offset > MAX_COORDINATE:
        raise RasterLimit("composed viewport bound")
    return scale, offset


def path_tokens(value, limit, scale, offset):
    if not value.startswith(("M", "m")):
        raise SvgError("path must start at a point")
    tokens = 0
    excursion = 0.0
    for match in PATH_GROUP.finditer(value):
        arity = PATH_COMMANDS[match[1].upper()]
        operands = numbers(match[2], maximum=max(0, limit - tokens))
        if (arity and (not operands or len(operands) % arity)) or (not arity and operands):
            raise SvgError("invalid path arity")
        tokens += 1 + len(operands)
        if tokens > limit:
            raise RasterLimit("path work bound")
        if match[1].islower():
            excursion += sum(map(abs, operands))
        elif operands:
            excursion = max(excursion, max(map(abs, operands)))
        if offset + scale * excursion > MAX_COORDINATE:
            raise RasterLimit("transformed path bound")
    return tokens


def prepare_svg(source, dpi, point_size, foreground):
    """Rebuild a capped SVG. Original XML and TeX metadata never reach QtSvg."""
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", foreground):
        raise SvgError("invalid foreground")
    raw = source.encode("utf-8")
    if len(raw) > MAX_SVG_BYTES:
        raise RasterLimit("SVG byte bound")
    if b"<!" in raw or b"<?" in raw:
        raise SvgError("declarations and processing instructions disabled")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise SvgError("malformed SVG") from error
    if root.tag != NS + "svg":
        raise SvgError("expected an SVG root")
    view_box = numbers(root.get("viewBox", ""), maximum=4)
    if len(view_box) != 4 or min(view_box[2:]) <= 0:
        raise SvgError("invalid viewBox")
    _, top, natural_width, natural_height = view_box
    scale = dpi * point_size / 72_000
    width = math.ceil(natural_width * scale) + 4
    height = math.ceil(natural_height * scale) + 4
    if max(width, height) > MAX_DIMENSION or width * height * 4 > MAX_IMAGE_BYTES:
        raise RasterLimit("individual raster bounds")
    descent = max(0, min(height, 2 + (top + natural_height) * scale))
    clean = ET.Element("svg", {"xmlns": NS[1:-1], "viewBox": root.attrib["viewBox"],
                               "width": str(width - 4), "height": str(height - 4)})
    viewport_scale, viewport_offset = check_viewport(clean, 1, 0)
    # Keep the existing geometry bounds in MathJax units for a shrinking root.
    pending = [(root, clean, 0, max(1, viewport_scale), viewport_offset, 1)]
    nodes = 0
    tokens = 0
    paths = 0
    while pending:
        element, target, depth, scale, offset, stroke_width = pending.pop()
        tag = element.tag.removeprefix(NS)
        if element.tag == NS + "text":
            raise MissingGlyph("host text fallback")
        if (element.tag != NS + tag or tag not in ELEMENT_ATTRS
                or (element.text or "").strip() or (element.tail or "").strip()):
            raise SvgError("unsupported SVG node")
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise RasterLimit("SVG tree bound")
        is_shape = tag in {"path", "rect"}
        if is_shape:
            if len(element):
                raise SvgError("unexpected shape children")
            paths += 1
        if tag == "path" and "d" not in element.attrib:
            raise SvgError("missing path")
        if tag == "svg" and depth:
            scale, offset = check_viewport(element, scale, offset)
        if tag in {"g", "path"} and "transform" in element.attrib:
            scale, offset = check_transform(element.attrib["transform"], scale, offset)
        for name, value in element.attrib.items():
            if name in METADATA:
                continue
            if name not in ELEMENT_ATTRS[tag]:
                raise SvgError("unsupported SVG attribute")
            if name == "d":
                # Empty SVG paths contribute no geometry. MathJax emits them
                # for spacing and invisible operators.
                if value:
                    tokens += path_tokens(value, MAX_PATH_TOKENS - tokens, scale, offset)
            elif name == "transform":
                pass  # Already validated and composed for this node.
            elif name in {"fill", "stroke"}:
                if value not in {"currentColor", "none", "black"}:
                    raise SvgError("unexpected paint")
                value = foreground if value != "none" else value
            elif name == "viewBox":
                axes = numbers(value, maximum=4)
                if len(axes) != 4 or min(axes[2:]) <= 0:
                    raise SvgError("invalid viewport")
            elif name in {"width", "height", "x", "y", "stroke-width"}:
                length = finite_length(value, ex=depth == 0)
                if name in {"width", "height", "stroke-width"} and length < 0:
                    raise SvgError("negative size")
                if tag == "rect" and offset + scale * abs(length) > MAX_COORDINATE:
                    raise RasterLimit("transformed rectangle bound")
                if name == "stroke-width":
                    stroke_width = length
            elif depth == 0 and name in {"role", "focusable", "style"}:
                if name == "style" and not re.fullmatch(r"vertical-align: " + NUMBER + r"(?:ex)?;", value):
                    raise SvgError("unsupported SVG style")
                continue
            else:
                raise SvgError("unexpected viewport metadata")
            if depth:
                target.set(name, value)
        if is_shape and scale * stroke_width > MAX_COORDINATE:
            raise RasterLimit("transformed stroke-width bound")
        children = [
            (child, ET.SubElement(target, child.tag.removeprefix(NS)), depth + 1, scale, offset, stroke_width)
            for child in element
        ]
        pending.extend(reversed(children))
    if not paths:
        raise SvgError("empty vector result")
    return Picture(ET.tostring(clean, encoding="utf-8"), width, height, descent)


def raster_png(picture):
    """Render the rebuilt local geometry to a F6-compatible RGBA8 PNG."""
    from PySide6.QtCore import QByteArray, QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer, QtSvg

    renderer = QSvgRenderer()
    renderer.setOptions(QtSvg.Option.Tiny12FeaturesOnly)
    if not renderer.load(QByteArray(picture.svg)):
        raise SvgError("Qt rejected local geometry")
    image = QImage(picture.width, picture.height, QImage.Format.Format_RGBA8888)
    if image.isNull():
        raise RasterLimit("Qt image allocation")
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter, QRectF(2, 2, picture.width - 4, picture.height - 4))
    finally:
        painter.end()
    rgba = image.constBits()
    if not any(rgba[3::4]):
        raise SvgError("Qt produced an empty raster")
    # QImage writes ancillary chunks with its general-purpose PNG encoder.
    # This transport intentionally carries only an RGBA8 header and pixel rows.
    stride = picture.width * 4
    scanlines = b"".join(b"\0" + rgba[start:start + stride].tobytes()
                         for start in range(0, len(rgba), stride))
    header = struct.pack(">IIBBBBB", picture.width, picture.height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", header)
            + _png_chunk(b"IDAT", zlib.compress(scanlines)) + _png_chunk(b"IEND", b""))


def _png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
