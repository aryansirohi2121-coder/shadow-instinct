"""Create an editable Demon Prodigy anatomy and outfit blockout in Blender.
Run from Blender's Python console with exec(open(path).read()).
This is a modelling starting point, not a production character or rig.
"""
import bpy, math
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, roughness=.55, metallic=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=roughness; p.inputs['Metallic'].default_value=metallic
    return m
skin=material('Skin - warm',(.48,.24,.17)); red=material('Crimson fabric',(.34,.015,.025)); black=material('Black leather',(.025,.025,.035)); gold=material('Warm trim',(.65,.27,.045),.4,.3); hair=material('Hair',(.018,.014,.021))
def ellipsoid(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for p in o.data.polygons:p.use_smooth=True
    return o
def limb(name,a,b,r1,r2,mat):
    mid=(Vector(a)+Vector(b))/2; d=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r1,radius2=r2,depth=d.length,location=mid)
    o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
    bevel=o.modifiers.new('Soft edges','BEVEL');bevel.width=.045;bevel.segments=3
    o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
ellipsoid('Torso', (0,0,1.33),(.33,.18,.40),skin)
ellipsoid('Pelvis', (0,0,1.01),(.245,.15,.18),black)
ellipsoid('Neck',(0,0,1.67),(.105,.10,.13),skin)
ellipsoid('Head',(0,0,1.86),(.145,.13,.205),skin)
ellipsoid('Hair cap',(0,.015,2.00),(.15,.13,.11),hair)
for x in (-.085,0,.085):
    limb('Hair spike',(x,0,2.00),(x*1.2,.02,2.18-abs(x)),.065,.005,hair)
for side in (-1,1):
    x=side
    ellipsoid('Shoulder',(.32*x,0,1.53),(.14,.15,.14),skin)
    limb('Upper arm',(.32*x,0,1.53),(.44*x,-.025,1.25),.13,.10,skin)
    limb('Forearm',(.44*x,-.025,1.25),(.32*x,-.20,1.43),.10,.075,skin)
    ellipsoid('Glove',(.32*x,-.20,1.43),(.095,.09,.11),black)
    limb('Thigh',(.15*x,0,1.02),(.21*x,0,.58),.17,.12,red)
    limb('Shin',(.21*x,0,.58),(.24*x,-.02,.13),.12,.075,black)
    ellipsoid('Shoe',(.24*x,-.09,.09),(.105,.20,.09),black)
    ellipsoid('Eye',(.058*x,-.124,1.89),(.033,.012,.015),black)
limb('Belt',(-.23,0,1.08),(.23,0,1.08),.045,.045,gold)
# Simple stage lighting and a transparent orthographic render setup.
world=bpy.context.scene.world; world.color=(.16,.16,.16)
def light(name,loc,power,size):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-3,-4,5),700,4);light('Rim',(3,2,4),900,3)
bpy.ops.object.camera_add(location=(3,-6,2.5));camera=bpy.context.object;camera.rotation_euler=(Vector((0,0,1.05))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=2.8
scene=bpy.context.scene;scene.camera=camera;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.render.film_transparent=True;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//') if False else '/Users/aryansirohi/Desktop/My first game/blender/demon_blockout.blend')
