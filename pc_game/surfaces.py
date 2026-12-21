"""UV mapped procedural playing surfaces."""
from pathlib import Path
from panda3d.core import (Geom,GeomNode,GeomVertexData,GeomVertexFormat,GeomVertexWriter,
                          GeomTriangles,TexturePool,Filename,SamplerState)


def surface(parent,name,x0,x1,y0,y1,z,color,filename,repeat_x,repeat_y):
    data=GeomVertexData(name,GeomVertexFormat.getV3n3t2(),Geom.UHStatic)
    v=GeomVertexWriter(data,"vertex")
    n=GeomVertexWriter(data,"normal")
    uv=GeomVertexWriter(data,"texcoord")
    for x,y,u,w in ((x0,y0,0,0),(x1,y0,repeat_x,0),(x1,y1,repeat_x,repeat_y),(x0,y1,0,repeat_y)):
        v.addData3(x,y,z); n.addData3(0,0,1); uv.addData2(u,w)
    tris=GeomTriangles(Geom.UHStatic)
    tris.addVertices(0,1,2); tris.addVertices(0,2,3); tris.closePrimitive()
    g=Geom(data); g.addPrimitive(tris)
    node=GeomNode(name); node.addGeom(g)
    path=parent.attachNewNode(node)
    path.setColor(*color,1)
    asset=Path(__file__).resolve().parent.parent/"assets"/"textures"/filename
    tex=TexturePool.loadTexture(Filename.fromOsSpecific(str(asset)))
    if tex:
        tex.setWrapU(SamplerState.WMRepeat); tex.setWrapV(SamplerState.WMRepeat)
        tex.setMinfilter(SamplerState.FTLinearMipmapLinear)
        tex.setMagfilter(SamplerState.FTLinear)
        tex.setAnisotropicDegree(8)
        path.setTexture(tex)
    return path
