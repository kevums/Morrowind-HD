"""Build the two held OpenMW folios and their temporary, curled page-turn poses."""
from dataclasses import dataclass, field
import math
from pathlib import Path
import struct
import sys

from folio_materials import write_materials

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "morrowread"))
from folio_mesh import av, named, pack, string
from build_assets import DATA as V450_DATA, record, sub

DATA = HERE / "stage/USRDIR/userdata/openmw/morrowread/content"
# Quad vertices begin at the bottom left, as seen by the reader.
FULL_UVS = ((0, 1), (1, 1), (1, 0), (0, 0))


@dataclass
class Shape:
    name: str
    texture: str
    color: tuple = (1., 1., 1.)
    emission: float = .08
    faces: list = field(default_factory=list)

    def quad(self, points, texcoords=FULL_UVS):
        self.faces.append((points, texcoords))


def geometry(shape, transform):
    verts, normals, uvs, indices = [], [], [], []
    for points, coordinates in shape.faces:
        points = [transform(*v) for v in points]
        a, b, c = points[:3]
        p, q = [[h[k]-a[k] for k in range(3)] for h in (b, c)]
        normal = [p[(k+1)%3]*q[(k+2)%3]-p[(k+2)%3]*q[(k+1)%3] for k in range(3)]
        length = math.sqrt(sum(v*v for v in normal))
        indices.extend(len(verts)+j for j in (0, 1, 2, 0, 2, 3))
        normals.extend([tuple(v/length for v in normal)]*4)
        verts.extend(points)
        uvs.extend(coordinates)
    n = len(verts)
    center = tuple(sum(p[k] for p in verts)/n for k in range(3))
    radius = max(math.dist(p, center) for p in verts)
    vectors = lambda rows, fmt: b"".join(pack(fmt, *v) for v in rows)
    return (string("NiTriShapeData") + pack("HI", n, 1) + vectors(verts, "3f")
            + pack("I", 1) + vectors(normals, "3f") + pack("4fIHI", *center, radius, 0, 1, 1)
            + vectors(uvs, "2f") + pack("HI", len(indices)//3, len(indices))
            + pack(f"{len(indices)}HH", *indices, 0))


def encode(shapes, transform):
    blocks = [b""]
    children = []
    materials = {}
    textures = {}
    for shape in shapes:
        mat = shape.color, shape.emission
        if mat not in materials:
            materials[mat] = len(blocks)
            blocks.append(string("NiMaterialProperty") + named(shape.name) + pack("H14f", 0,
                *shape.color, *shape.color, 0., 0., 0., *(v*shape.emission for v in shape.color), 0., 1.))
        props = [materials[mat]]
        if shape.texture:
            if shape.texture not in textures:
                source = len(blocks)
                path = "textures\\morrowread\\" + shape.texture + ".tga"
                blocks.append(string("NiSourceTexture") + named(shape.texture) + pack("B", 1) + string(path)
                              + pack("3IB", 2, 0, 0, 1))  # true color, no mipmaps
                textures[shape.texture] = len(blocks)
                # Only the base texture slot is in use. Clamp, LINEAR and UV set 0.
                blocks.append(string("NiTexturingProperty") + named(shape.texture)
                              + pack("HIIIiIII6x", 0, 2, 1, 1, source, 0, 1, 0))
            props.append(textures[shape.texture])
        index = len(blocks)
        children.append(index)
        blocks.append(string("NiTriShape") + av(shape.name, props) + pack("ii", index+1, -1))
        blocks.append(geometry(shape, transform))
    blocks[0] = (string("NiNode") + av("MorrowRead", []) + pack("I", len(children))
                 + pack(f"{len(children)}iI", *children, 0))
    return (b"NetImmerse File Format, Version 4.0.0.2\n" + pack("II", 0x04000002, len(blocks))
            + b"".join(blocks) + pack("Ii", 1, 0))


def leaf_height(x):
    # Each gathering fans upward out of the hinge, then falls gently toward its fore-edge.
    t = min(1, abs(x)/7.1)
    return .12 + .54*(1-math.exp(-6*t)) + .10*math.sin(math.pi*t) - .12*t*t


def leaf(shape, left, bottom, top, turned=False, returning=False):
    x0, x1 = (-7.09, -.045) if left else (.045, 7.09)
    def column(t, y):
        x = x0 + t*(x1-x0)
        z = leaf_height(x)
        if turned:
            distance = (1-t) if left else t
            sign = -1 if left else 1
            arc=.72 if returning else .60
            x = sign*(.045 + 7.04*(arc*math.sin(math.pi*.93*distance)+.025*distance))
            z = .15 + (3.2 if returning else 3.85)*distance**1.23 + .14*math.sin(distance*math.pi)
            y += .11*distance*(1 if y > 0 else -1)
        return (x, y, z)
    for i in range(12):
        a, b = i/12, (i+1)/12
        points = (column(a,bottom),column(b,bottom),column(b,top),column(a,top))
        uv = ((a,1),(b,1),(b,0),(a,0))
        shape.quad(points, uv)
        if turned:
            # The reverse is inked too. Reverse its horizontal UV so its
            # letters face the reader when the tip folds back over the seam.
            shape.quad(points[::-1], [(1-u,v) for u,v in uv[::-1]])


def band(shape, lo, hi, bottom, top, get_z, thickness):
    # Cover and page-block side walls, including the two visible deckled ends.
    for i in range(8):
        a, b = lo+(hi-lo)*i/8, lo+(hi-lo)*(i+1)/8
        za, zb = get_z(a), get_z(b)
        uv = ((i/8,1),((i+1)/8,1),((i+1)/8,0),(i/8,0))
        shape.quad(((a,bottom,za-thickness),(b,bottom,zb-thickness),(b,bottom,zb),(a,bottom,za)), uv)
        shape.quad(((b,top,zb-thickness),(a,top,za-thickness),(a,top,za),(b,top,zb)), uv)
    za, zb = get_z(lo), get_z(hi)
    shape.quad(((lo,top,za-thickness),(lo,bottom,za-thickness),(lo,bottom,za),(lo,top,za)))
    shape.quad(((hi,bottom,zb-thickness),(hi,top,zb-thickness),(hi,top,zb),(hi,bottom,zb)))


def folio(grip, turn=None, close=False, single=False):
    right=(0,-.361,.933)
    up=(-.031,.934,.355)
    face=(-.999,-.046,.024)
    center=(.20,11.86,-10.39) if grip == "one" else (.20,13.51,-14.67)
    def transform(x,y,z):
        # Lift the binding from the v4.50 overlay calibration so both lower
        # corners stay visible. Pitch the top slightly away from the reader.
        # The same proportions in either grip keep the printed type natural.
        if single:
            # Fold both boards against the back, center the surviving front
            # leaf on the grip and raise it into the space above the spread.
            x=(x-3.56)*(1.34 if close else 1.43)
            y=y*(1.10 if close else 1.24)+(1.30 if close else 1.90)
        if close:
            x *= 1.19
            y *= 1.19
        if grip=="two":
            x = 1.10*x + .54
            y *= 1.08
        z += -.17*y + .035*x
        y += 2.65 if close else 1.58
        return tuple(center[i]+1.92*(x*right[i]+y*up[i]+z*face[i]) for i in range(3))
    cover = Shape("Tooled calfskin boards", "binding")
    edges = Shape("Sewn paper gatherings", "fore_edge")
    spine = Shape("Bound spine", "binding")
    ribbon = Shape("Woven bookmark", "", (.19,.34,.37), .12)
    pieces = [cover, edges, spine, ribbon]
    for left in ((False,) if single else (True, False)):
        lo,hi=(-7.56, -.04) if left else (.04,7.56)
        z = lambda x: -.42 + .05*abs(x)
        board=((lo,-5.53,z(lo)),(hi,-5.53,z(hi)),(hi,5.53,z(hi)),(lo,5.53,z(lo)))
        cover.quad(board)
        cover.quad([(x,y,h-.18) for x,y,h in board[::-1]])
        band(cover, lo, hi, -5.53, 5.53, z, .18)
        a,b=(-7.09,-.045) if left else (.045,7.09)
        band(edges, a,b,-5.09,5.09,leaf_height,.48)
        side="left" if left else "right"
        page = Shape("MorrowRead " + side + " leaf", "leaf_" + side, (1.,1.,1.), .47)
        leaf(page, left,-5.09,5.09)
        pieces.append(page)
    if single:
        folded=Shape("Turned-back calfskin cover","binding")
        flap=((.06,-5.48,-.66),(7.46,-5.48,-.30),(7.46,5.48,-.30),(.06,5.48,-.66))
        folded.quad(flap)
        folded.quad([(x,y,h-.12) for x,y,h in flap[::-1]])
        band(folded,.06,7.46,-5.48,5.48,lambda x:-.66+.048*x,.12)
        pieces.append(folded)
    spine.quad(((-.24,-5.34,.107),(.24,-5.34,.107),(.24,5.34,.107),(-.24,5.34,.107)))
    ribbon.quad(((-.18,-5.91,-.05),(.17,-5.83,-.047),(.13,-5.08,.11),(-.15,-5.08,.11)))
    if grip=="two":
        # A calfskin tie hangs from the outer board to the open left palm.
        # This preserves the leaf proportions when the second hand is raised.
        tie=Shape("Left cover tie", "binding")
        sections=[(-7.35,-4.35,.0),(-7.69,-4.79,-.03),(-8.20,-5.16,-.11),
                  (-8.69,-5.36,-.18),(-9.04,-5.66,-.25)]
        if single:
            sections=[(x+7.4,y,z) for x,y,z in sections]
        for a,b in zip(sections,sections[1:]):
            ax,ay,az=a
            bx,by,bz=b
            quad=((ax,ay-.14,az),(ax,ay+.14,az),(bx,by+.14,bz),(bx,by-.14,bz))
            tie.quad(quad)
            tie.quad(quad[::-1])
        pieces.append(tie)
    if turn:
        sheet = Shape("MorrowRead turning leaf", "leaf_turn", (1.,1.,1.), .47)
        leaf(sheet, turn == "prev" and not single, -5.09, 5.09, True,single and turn=="prev")
        pieces.append(sheet)
    return encode(pieces, transform)


def variants():
    for grip in ("one", "two"):
        for close in (False, True):
            name = ("close_" if close else "") + grip
            yield name, grip, None, close, False
            for turn in ("next", "prev"):
                yield f"turn_{name}_{turn}", grip, turn, close, False
    for grip in ("one","two"):
        for close in (False,True):
            name=("c_" if close else "")+grip
            yield "s_"+name,grip,None,close,True
            for turn in ("next","prev"):
                yield f"st_{name}_{turn}",grip,turn,close,True


def plugin():
    # The temporary held objects let Lua frame close-ups and show a physical
    # curl while retaining the original inventory book record and ID.
    esp = bytearray((V450_DATA / "MorrowRead.esp").read_bytes())
    hedr=esp.index(b"HEDR")
    length=struct.unpack_from("<I",esp,hedr+4)[0]
    count_offset=hedr+8+length-4
    assert struct.unpack_from("<I",esp,count_offset)[0]==4
    added = [name for name, *_ in variants() if name not in ("one", "two")]
    struct.pack_into("<I",esp,count_offset,4+len(added))
    data=struct.pack("<fihHffH6BI",0,0,3,100,1,1,0,0,0,0,0,0,0,0)
    for name in added:
        esp.extend(record("WEAP",sub("NAME","morrowread_"+name),sub("MODL","morrowread\\"+name+".nif"),
                          sub("FNAM","MorrowRead Folio"),sub("WPDT",data),sub("ITEX",r"m\tx_book_01.dds")))
    (DATA/"MorrowRead.esp").write_bytes(esp)


if __name__=="__main__":
    materials=DATA/"Textures/morrowread"
    write_materials(materials)
    (materials/"leaf_turn.tga").write_bytes((materials/"leaf_right.tga").read_bytes())
    meshes=DATA/"Meshes/morrowread"
    meshes.mkdir(exist_ok=True,parents=True)
    for name, grip, turn, close, single in variants():
        (meshes/f"{name}.nif").write_bytes(folio(grip,turn,close,single))
    plugin()
