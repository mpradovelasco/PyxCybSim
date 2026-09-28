"""Read-only PDF page inventory and deterministic visual QA contact sheets.

Run with the bundled document Python (pypdf/Pillow) through run_monitored.py.
Uses Poppler for rendering; never writes or repairs the input PDF.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw
from pypdf import PdfReader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--pages", help="Comma-separated one-based pages to render at 130 DPI")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(args.pdf)
    pages = []
    for number, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        body = [line for line in lines if not line.isdigit() and line != "PyxCybSim"]
        pages.append({"page": number, "rotation": page.rotation,
                      "box": [float(v) for v in page.mediabox], "chars": len(text),
                      "images": len(page.images), "possible_blank": len(body) <= 1 and len(text) < 160,
                      "start": text[:180], "end": text[-180:]})
        if number % 50 == 0:
            print(f"Inventoried {number} pages", flush=True)
    report = {"pdf": str(args.pdf.resolve()), "sha256": hashlib.sha256(args.pdf.read_bytes()).hexdigest(),
              "page_count": len(pages), "rotated": [p["page"] for p in pages if p["rotation"]],
              "possible_blank": [p["page"] for p in pages if p["possible_blank"]], "pages": pages}
    (args.out / "inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "pages"}), flush=True)
    if args.render:
        subprocess.run(["pdftoppm", "-scale-to", "420", "-png", str(args.pdf), str(args.out / "thumb")], check=True)
        paths = sorted(args.out.glob("thumb-*.png"))
        for offset in range(0, len(paths), 20):
            sheet = Image.new("RGB", (1200, 1840), "#dddddd")
            draw = ImageDraw.Draw(sheet)
            for index, path in enumerate(paths[offset:offset + 20]):
                with Image.open(path) as im:
                    im.thumbnail((290, 425))
                    x, y = (index % 4) * 300, (index // 4) * 368
                    im.thumbnail((285, 340))
                    sheet.paste(im, (x + (300 - im.width) // 2, y + 23))
                    draw.text((x + 8, y + 5), str(offset + index + 1), fill="black")
            sheet.save(args.out / f"contact-{offset + 1:03}.png")
            print(f"Rendered contact sheet {offset + 1}", flush=True)
    if args.pages:
        for number in args.pages.split(","):
            subprocess.run(["pdftoppm", "-f", number, "-l", number, "-r", "130", "-singlefile", "-png",
                            str(args.pdf), str(args.out / f"page-{int(number):03}")], check=True)


if __name__ == "__main__":
    main()
