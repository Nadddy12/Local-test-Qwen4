# Builds crystal_pedestal.glb: a beveled sci-fi pedestal textured with
# crate_tex.png plus a faceted floating glowing cyan crystal.
# Run with: blender.exe --background --python build_model.py
import math
import os
import bpy
import bmesh
from mathutils import Matrix

OUT = r"D:\Local AI\mcp-test\codex\crystal_pedestal.glb"
TEX = r"D:\Local AI\mcp-test\codex\crate_tex.png"

bpy.ops.wm.read_factory_settings(use_empty=True)


def make_box(name, sx, sy, sz, z):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = Matrix.Translation((0, 0, z)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bpy.context.collection.objects.link(ob)
    return ob


def make_cyl(name, verts, radius, depth, z):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, 0, z)
    bpy.context.collection.objects.link(ob)
    return ob


def make_torus(name, major, minor, z):
    me = bpy.data.meshes.new(name)
    # torus via manual rings
    bm = bmesh.new()
    R, r = major, minor
    nu, nv = 48, 12
    grid = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        row = []
        for j in range(nv):
            b = 2 * math.pi * j / nv
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            zz = r * math.sin(b)
            row.append(bm.verts.new((x, y, zz)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            v1 = grid[i][j]
            v2 = grid[(i + 1) % nu][j]
            v3 = grid[(i + 1) % nu][(j + 1) % nv]
            v4 = grid[i][(j + 1) % nv]
            bm.faces.new((v1, v2, v3, v4))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, 0, z)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def make_crystal(name, z):
    bm = bmesh.new()
    N = 6
    levels = [(0.00, 0.02), (0.25, 0.27), (0.95, 0.31), (1.35, 0.02)]
    rows = []
    for (zz, r) in levels:
        if r <= 0.021:
            rows.append([bm.verts.new((0, 0, zz))])
        else:
            rows.append([bm.verts.new((r * math.cos(2 * math.pi * k / N + math.pi / N),
                                       r * math.sin(2 * math.pi * k / N + math.pi / N),
                                       zz)) for k in range(N)])
    for k in range(N):  # bottom fan
        bm.faces.new((rows[0][0], rows[1][(k + 1) % N], rows[1][k]))
    for k in range(N):  # side quads
        bm.faces.new((rows[1][k], rows[1][(k + 1) % N],
                      rows[2][(k + 1) % N], rows[2][k]))
    for k in range(N):  # top fan
        bm.faces.new((rows[3][0], rows[2][k], rows[2][(k + 1) % N]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, 0, z)
    bpy.context.collection.objects.link(ob)
    return ob


def add_bevel(ob, width, segments=2):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(40)


def apply_bevel(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="Bevel")


def smart_uv(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.03)
    bpy.ops.object.mode_set(mode="OBJECT")


# --------------------------------------------------------------- pedestal
base = make_box("BaseSlab", 1.70, 1.70, 0.18, 0.09)
tier = make_box("Tier", 1.25, 1.25, 0.42, 0.39)
column = make_cyl("Column", 8, 0.45, 0.90, 1.05)
cap = make_cyl("TopCap", 8, 0.60, 0.14, 1.57)
ring = make_torus("GlowRing", 0.50, 0.022, 1.655)

parts = [base, tier, column, cap]
for ob, w in [(base, 0.035), (tier, 0.03), (column, 0.02), (cap, 0.025)]:
    add_bevel(ob, w, 3 if ob is base else 2)
    apply_bevel(ob)

# ---------------------------------------------------------------- crystal
crystal = make_crystal("Crystal", 2.05)

# --------------------------------------------------------------- materials
tex_img = bpy.data.images.load(TEX)

ped_mat = bpy.data.materials.new("PedestalMat")
ped_mat.use_nodes = True
nt = ped_mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
img_node = nt.nodes.new("ShaderNodeTexImage")
img_node.image = tex_img
img_node.location = (-400, 200)
nt.links.new(img_node.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Metallic"].default_value = 0.9
bsdf.inputs["Roughness"].default_value = 0.38

ring_mat = bpy.data.materials.new("RingMat")
ring_mat.use_nodes = True
rb = ring_mat.node_tree.nodes["Principled BSDF"]
rb.inputs["Base Color"].default_value = (0.02, 0.25, 0.30, 1.0)
rb.inputs["Metallic"].default_value = 0.2
rb.inputs["Roughness"].default_value = 0.3
rb.inputs["Emission Color"].default_value = (0.10, 0.95, 1.00, 1.0)
rb.inputs["Emission Strength"].default_value = 6.0

cry_mat = bpy.data.materials.new("CrystalMat")
cry_mat.use_nodes = True
cb = cry_mat.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (0.04, 0.45, 0.60, 1.0)
cb.inputs["Metallic"].default_value = 0.0
cb.inputs["Roughness"].default_value = 0.12
cb.inputs["Emission Color"].default_value = (0.10, 0.95, 1.00, 1.0)
cb.inputs["Emission Strength"].default_value = 4.0

for ob in parts:
    ob.data.materials.clear()
    ob.data.materials.append(ped_mat)
ring.data.materials.append(ring_mat)
crystal.data.materials.append(cry_mat)

# ------------------------------------------------------------------- UVs
for ob in parts + [ring, crystal]:
    smart_uv(ob)

# ------------------------------------------- join pedestal parts + export
bpy.ops.object.select_all(action="DESELECT")
for ob in parts + [ring]:
    ob.select_set(True)
bpy.context.view_layer.objects.active = base
bpy.ops.object.join()
pedestal = bpy.context.view_layer.objects.active
pedestal.name = "Pedestal"
pedestal.data.name = "PedestalMesh"
crystal.name = "Crystal"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB")
print("WROTE", OUT, os.path.getsize(OUT), "bytes")
