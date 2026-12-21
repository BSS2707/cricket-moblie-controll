"""Original procedural meshes, built in metres."""
from panda3d.core import Geom, GeomNode, GeomVertexData, GeomVertexFormat, GeomVertexWriter, GeomTriangles
from math import sin, cos, pi, sqrt


def mesh(name, vertices, triangles):
    data = GeomVertexData(name, GeomVertexFormat.getV3n3(), Geom.UHStatic)
    data.setNumRows(len(vertices))
    pos = GeomVertexWriter(data, "vertex")
    normal = GeomVertexWriter(data, "normal")
    for p, n in vertices:
        pos.addData3(*p)
        normal.addData3(*n)
    faces = GeomTriangles(Geom.UHStatic)
    for a, b, c in triangles:
        faces.addVertices(a, b, c)
    faces.closePrimitive()
    geom = Geom(data)
    geom.addPrimitive(faces)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


def box_mesh():
    vertices, faces = [], []
    for axis in range(3):
        for sign in (-1, 1):
            normal = [0, 0, 0]
            normal[axis] = sign
            u, v = (axis + 1) % 3, (axis + 2) % 3
            start = len(vertices)
            for a, b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                p = [0, 0, 0]
                p[axis], p[u], p[v] = sign * .5, a * .5, b * .5
                vertices.append((tuple(p), tuple(normal)))
            faces.extend([(start,start+1,start+2),(start,start+2,start+3)] if sign > 0 else
                         [(start,start+2,start+1),(start,start+3,start+2)])
    return mesh("box", vertices, faces)


def sphere_mesh():
    vertices, faces = [], []
    for i in range(13):
        lat = pi * i / 12
        for j in range(21):
            lon = 2*pi*j/20
            p = (sin(lat)*cos(lon), sin(lat)*sin(lon), cos(lat))
            vertices.append((p,p))
    for i in range(12):
        for j in range(20):
            a = i*21+j
            faces.extend(((a,a+21,a+1),(a+1,a+21,a+22)))
    return mesh("sphere", vertices, faces)


class Shapes:
    def __init__(self):
        self.box_node = box_mesh()
        self.sphere_node = sphere_mesh()

    def box(self, parent, pos, size, color):
        node = parent.attachNewNode(self.box_node.makeCopy())
        node.setPos(*pos)
        node.setScale(*size)
        node.setColor(*color, 1)
        return node

    def sphere(self, parent, pos, size, color):
        node = parent.attachNewNode(self.sphere_node.makeCopy())
        node.setPos(*pos)
        node.setScale(*size)
        node.setColor(*color, 1)
        return node


def ring(parent, inner, outer, height, color, segments=128):
    vertices, faces = [], []
    for i in range(segments + 1):
        t = 2*pi*i/segments
        for r in (inner, outer):
            vertices.append(((r*cos(t),r*sin(t),height),(0,0,1)))
    for i in range(segments):
        a = i*2
        faces.extend(((a,a+1,a+2),(a+1,a+3,a+2)))
    node = parent.attachNewNode(mesh("ring",vertices,faces))
    node.setColor(*color,1)
    node.setTwoSided(True)
    return node
