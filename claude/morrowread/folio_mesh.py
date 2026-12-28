"""Small original rigid Morrowind NIF for the open, hand-held folio."""
import math
import struct


def pack(fmt, *args):
    return struct.pack("<" + fmt, *args)


def string(value):
    data = value.encode("ascii")
    return pack("I", len(data)) + data


def named(value):
    return string(value) + pack("ii", -1, -1)


def av(name, props):
    identity = (1, 0, 0, 0, 1, 0, 0, 0, 1)
    return (named(name) + pack("H3f9ff3fI", 14, 0, 0, 0, *identity, 1, 0, 0, 0, len(props))
            + pack(f"{len(props)}iI", *props, 0))


def mesh(shapes):
    blocks = [string("NiNode") + av("MorrowRead", []) + pack("I", len(shapes))
              + pack(f"{len(shapes)}iI", *(1 + i * 3 for i in range(len(shapes))), 0)]
    for name, faces, color, emission in shapes:
        i = len(blocks)
        blocks.append(string("NiTriShape") + av(name, [i + 2]) + pack("ii", i + 1, -1))
        verts, normals, indices = [], [], []
        for quad in faces:
            a, b, c = quad[:3]
            u, v = [[r[k] - a[k] for k in range(3)] for r in (b, c)]
            normal = [u[(k + 1) % 3] * v[(k + 2) % 3] - u[(k + 2) % 3] * v[(k + 1) % 3] for k in range(3)]
            length = math.sqrt(sum(x * x for x in normal))
            start = len(verts)
            normals.extend([tuple(x / length for x in normal)] * 4)
            verts.extend(quad)
            indices.extend(start + j for j in (0, 1, 2, 0, 2, 3))
        n = len(verts)
        center = tuple(sum(pt[k] for pt in verts) / n for k in range(3))
        radius = max(math.dist(pt, center) for pt in verts)
        def vectors(array):
            return b"".join(pack("3f", *v) for v in array)
        blocks.append(string("NiTriShapeData") + pack("HI", n, 1) + vectors(verts)
                      + pack("I", 1) + vectors(normals) + pack("4fIHI", *center, radius, 0, 0, 0)
                      + pack("HI", len(indices) // 3, len(indices)) + pack(f"{len(indices)}HH", *indices, 0))
        blocks.append(string("NiMaterialProperty") + named(name) + pack("H14f", 0, *color, *color,
                      0, 0, 0, *(c * emission for c in color), 0, 1))
    return (b"NetImmerse File Format, Version 4.0.0.2\n" + pack("II", 0x04000002, len(blocks))
            + b"".join(blocks) + pack("Ii", 1, 0))


def box(lo, hi):
    x, y, z = lo
    X, Y, Z = hi
    vertices = [(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    return [[vertices[i] for i in face] for face in
            ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]


def folio(grip):
    # The game's first-person one- and two-handed idles use different wrist
    # bases. Put the binding above and inward from the palm in each local
    # basis. The corners sit outside the reading area, exposing the cover.
    right=(0,-0.361,0.933)
    up=(-0.031,0.934,0.355)
    face=(-0.999,-0.046,0.024)
    scale=1.92
    # The second grip opens the cover out towards the raised left hand,
    # keeping the opposite corner at the right thumb.
    center=(0.20,11.86,-10.39) if grip=="one" else (0.20,13.51,-14.67)
    width=1.0 if grip=="one" else 1.32
    def transform(x,y,z):
        return tuple(center[i]+scale*(x*width*right[i]+y*up[i]+z*face[i]) for i in range(3))
    shapes=[]
    def pieces(name, faces, color):
        shapes.append((name, [[transform(*v) for v in quad] for quad in faces], color, 0.12))
    for side in (-1,1):
        # Two sewn gatherings open at a shallow angle over a bound cover.
        def slope(faces):
            return [[(x,y,z+0.06*abs(x)) for x,y,z in quad] for quad in faces]
        x=sorted([0,side*7.4])
        pieces("Leather",slope(box((x[0],-5.4,-0.65),(x[1],5.4,-0.40))),(0.32,0.12,0.07))
        x=sorted([side*0.1,side*7.12])
        pieces("Leaves",slope(box((x[0],-5.1,-0.40),(x[1],5.1,0.15))),(0.87,0.78,0.56))
        for z in (-0.28,-0.12):
            edge=sorted([side*0.17,side*7.06])
            pieces("Page edges",slope(box((edge[0],-5.12,z),(edge[1],-5.08,z+0.025))),(0.54,0.43,0.29))
    pieces("Ribbon",box((-0.18,-5.85,-0.38),(0.18,-4.88,-0.30)),(0.28,0.37,0.47))
    return mesh(shapes)
