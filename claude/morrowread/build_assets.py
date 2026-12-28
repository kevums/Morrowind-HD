"""Rebuild the MorrowRead TES3 plugin and bundled, original demonstration EPUB."""
from pathlib import Path
import struct
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
from xml.sax.saxutils import escape
from folio_mesh import box, folio, mesh

HERE = Path(__file__).resolve().parent
STAGE = HERE / "stage"
DATA = STAGE / "USRDIR/userdata/openmw/morrowread/content"


def sub(name, value):
    if isinstance(value, str):
        value = value.encode("ascii") + b"\0"
    return struct.pack("<4sI", name.encode(), len(value)) + value


def record(name, *fields):
    data = b"".join(fields)
    return struct.pack("<4sIII", name.encode(), len(data), 0, 0) + data


def write_esp():
    header = struct.pack("<fI32s256sI", 1.3, 0, b"MorrowRead", b"Read EPUB books in real time.", 4)
    records = [record("TES3", sub("HEDR", header), sub("MAST", "Morrowind.esm"),
                      sub("DATA", struct.pack("<Q", 79837557)))]
    icon = sub("ITEX", r"m\tx_book_01.dds")
    records.append(record("BOOK", sub("NAME", "morrowread"), sub("MODL", r"m\Text_Folio_01.nif"),
                          sub("FNAM", "MorrowRead"), sub("BKDT", struct.pack("<fiiii", 0.5, 0, 0, -1, 0)),
                          icon, sub("TEXT", "Open this folio to choose a book from your MorrowRead library.")))
    # Each grip gets its own mesh pivot in the hand slot.
    for grip in ("one","two"):
        data = struct.pack("<fihHffH6BI", 0, 0, 3, 100, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0)
        records.append(record("WEAP", sub("NAME", "morrowread_hold_" + grip),
                              sub("MODL", f"morrowread\\{grip}.nif"),
                              sub("FNAM", "MorrowRead Folio"), sub("WPDT", data), icon))
    # Morrowind raises the other arm for its carried-light idle. A non-emitting
    # leather tab uses that pose without adding light to the player's cell.
    records.append(record("LIGH",sub("NAME","morrowread_strap"),sub("MODL",r"morrowread\strap.nif"),
                          sub("FNAM","Folio strap"),sub("LHDT",struct.pack("<fiiiIi",0,0,-1,0,0,2)),icon))
    (DATA / "MorrowRead.esp").write_bytes(b"".join(records))


def write_sample():
    folder = DATA / "morrowread/books"
    folder.mkdir(parents=True, exist_ok=True)
    sections = [
        ("By the window", [
            "A traveler took the chair nearest the window. The shutters stood open. Across the street, a woman weighed six pears against a brass weight. Each time she set a pear down the pan dipped a little and found its level again.",
            "The traveler opened a folio on the table. The paper had been folded into gatherings and sewn through the middle with red thread. One loose end still showed above the uppermost stitch.",
            "Outside, the seller wrapped the pears and passed them over the counter. The customer took the parcel in both hands. The traveler had reached the bottom of the page by the time the customer passed out of sight.",
            "The next leaf caught against the one beneath it. It came free with a little rustle. Someone walked past the open shutters humming three notes, and a moment later a second voice took up the tune.",
        ]),
        ("The bookmark", [
            "At the back of the folio was a thin strip of blue cloth. The traveler drew it between two pages and left the end hanging over the spine. Blue would be easy to find in poor light.",
            "When the room began to cool, a lamp was brought to the table. The traveler turned back to the blue cloth. The same line waited there, halfway through a sentence, where it had been left.",
        ]),
    ]
    with ZipFile(folder / "The Window Seat.epub", "w") as book:
        def add(name, content, method=ZIP_DEFLATED):
            entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            book.writestr(entry, content.encode("utf-8"), compress_type=method)

        add("mimetype", "application/epub+zip", ZIP_STORED)
        add("META-INF/container.xml", '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        add("EPUB/package.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:morrowread:window-seat</dc:identifier><dc:title>The Window Seat</dc:title><dc:language>en</dc:language><meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata><manifest><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        add("EPUB/nav.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><ol><li><a href="a.xhtml">By the window</a></li><li><a href="b.xhtml">The bookmark</a></li></ol></nav></body></html>')
        for filename, (title, paragraphs) in zip(("a", "b"), sections):
            body = "".join(f"<p>{escape(p)}</p>" for p in paragraphs)
            add(f"EPUB/{filename}.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{title}</title></head><body><h1>{title}</h1>{body}</body></html>')


if __name__ == "__main__":
    meshes=DATA / "Meshes/morrowread"
    meshes.mkdir(exist_ok=True,parents=True)
    for name in ("one","two"):
        (meshes / f"{name}.nif").write_bytes(folio(name))
    (meshes / "strap.nif").write_bytes(mesh([("Palm tab",box((-0.3,-0.6,0),(0.3,0.6,1.1)),(0.26,0.13,0.08),0.1)]))
    write_esp()
    write_sample()
