"""Headless build step run in the *full editor* with -ExecutePythonScript."""
from pathlib import Path
import gc
import json
import sys
import time

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from windward_scene import PROJECT, INPUTS, ASSETS, City, decompose, triangle_chunks

ROOT = "/Game/Windward"
LEVEL = ROOT + "/City"
elib = ue.EditorAssetLibrary
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
matlib = ue.MaterialEditingLibrary
pr = ue.MaterialProperty

def save(asset):
    if not elib.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())

def make_material(name, metal, roughness, emissive):
    material = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT + "/Materials", ue.Material, ue.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("Failed creating material " + name)
    material.set_editor_property("two_sided", True)
    def expr(cls, x, y):
        return matlib.create_material_expression(material, cls, x, y)
    def scalar(v,x,y):
        node = expr(ue.MaterialExpressionConstant,x,y)
        node.set_editor_property("r", float(v))
        return node
    def link(node, prop):
        if not matlib.connect_material_property(node, "", prop):
            raise RuntimeError("Unconnected shader pin " + str(prop))
    rgb = expr(ue.MaterialExpressionVertexColor, -610, -80)
    link(rgb, pr.MP_BASE_COLOR)
    link(scalar(roughness,-340,240), pr.MP_ROUGHNESS)
    link(scalar(metal,-340,120), pr.MP_METALLIC)
    if emissive > 0:
        mult = expr(ue.MaterialExpressionMultiply,-300,395)
        matlib.connect_material_expressions(rgb,"",mult,"A")
        matlib.connect_material_expressions(scalar(emissive * 4.5,-620,480),"",mult,"B")
        link(mult,pr.MP_EMISSIVE_COLOR)
    matlib.recompile_material(material)
    save(material)
    return material

def build_prototype(scene, part, name, material, collide):
    pos, rgb, index = scene.buffers(part)
    dynamic = ue.DynamicMesh()
    for vertices, colors in triangle_chunks(pos,rgb,index):
        buffer = ue.GeometryScriptSimpleMeshBuffers()
        buffer.set_editor_property("vertices",[ue.Vector(*v) for v in vertices])
        buffer.set_editor_property("vertex_colors",[ue.LinearColor(*c) for c in colors])
        buffer.set_editor_property("triangles",[ue.IntVector(j,j+1,j+2) for j in range(0,len(vertices),3)])
        # Independent local UVs keep tangents valid even on flat, untextured faces.
        buffer.set_editor_property("uv0",[ue.Vector2D(0,0),ue.Vector2D(1,0),ue.Vector2D(0,1)]*(len(vertices)//3))
        ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffer, 0)
    if dynamic.get_triangle_count()!=len(index)//3:
        raise RuntimeError("Geometry Script dropped triangles in " + name)
    ue.GeometryScript_Normals.set_per_face_normals(dynamic)
    cfg = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    cfg.set_editor_property("enable_recompute_normals",False)
    cfg.set_editor_property("enable_recompute_tangents",True)
    cfg.set_editor_property("enable_nanite",False)
    cfg.set_editor_property("enable_collision",collide)
    if collide:
        cfg.set_editor_property("collision_mode",ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, ROOT + "/Meshes/" + name, cfg)
    if mesh is None:
        raise RuntimeError("Could not build asset %s: %s" % (name,outcome))
    if not mesh.get_editor_property("static_materials"):
        slot = ue.StaticMaterial()
        slot.set_editor_property("material_slot_name","Windward")
        slot.set_editor_property("material_interface",material)
        mesh.set_editor_property("static_materials",[slot])
    mesh.set_material(0,material)
    save(mesh)
    return mesh

def spawn(cls,name,loc,rot=None,folder="Light"):
    actor=actors.spawn_actor_from_class(cls,ue.Vector(*loc),rot or ue.Rotator())
    if actor is None:raise RuntimeError("Unable to create actor "+name)
    actor.set_actor_label(name)
    actor.set_folder_path("Windward/"+folder)
    return actor

def place_file(path, stats):
    scene = City(path)
    meshes = {}
    materials = {}
    parts = list(scene.parts())
    stage = path.stem
    for num,(i,j,part) in enumerate(parts):
        mat = part.get("material",-1)
        if mat not in materials:
            materials[mat]=make_material("M_%s_%03d"%(stage,mat+1), *scene.material(part)[:3])
        tag = scene.doc["meshes"][i].get("name","")
        collide = stage=="city" and not tag.startswith(("麦穗","麦田","虞美人","白杨枝簇","飞鸟","晴光水珠","轮下飞沫"))
        name="SM_%s_%04d_%02d"%(stage,i,j)
        meshes[i,j]=build_prototype(scene,part,name,materials[mat],collide)
        if num%20==0:
            gc.collect()
            ue.log("Windward {} mesh {} of {}".format(stage,num+1,len(parts)))
    actor_count=0
    for group,tag,i,matrix in scene.placements():
        loc,forward,up,scale=decompose(matrix)
        rot=ue.MathLibrary.make_rot_from_xz(ue.Vector(*forward),ue.Vector(*up))
        for j,part in enumerate(scene.doc["meshes"][i]["primitives"]):
            actor=spawn(ue.StaticMeshActor,tag+" / "+str(j+1),loc,rot,stage+"/"+group.replace("/","-"))
            comp=actor.get_component_by_class(ue.StaticMeshComponent)
            comp.set_static_mesh(meshes[i,j])
            comp.set_material(0,materials[part.get("material",-1)])
            actor.set_actor_scale3d(ue.Vector(*scale))
            if not comp.get_editor_property("static_mesh"):
                raise RuntimeError("Static mesh assignment failed for " + tag)
            actor_count+=1
    stats[stage]={"assets":len(meshes),"actors":actor_count,"materials":len(materials)}
    ue.log("Windward imported %s: %s"%(stage,stats[stage]))

def world(v):
    # Shot coordinates are specified in Blender metres with +Y north.
    return v[1]*100.,v[0]*100.,v[2]*100.

def lighting():
    spawn(ue.SkyAtmosphere, "Atmosphere",(0,0,0))
    sun=spawn(ue.DirectionalLight,"Late afternoon",(0,0,13000),ue.Rotator(roll=0,pitch=-41,yaw=44))
    sun_c=sun.get_component_by_class(ue.DirectionalLightComponent)
    sun_c.set_mobility(ue.ComponentMobility.MOVABLE)
    sun_c.set_editor_property("atmosphere_sun_light",True)
    sun_c.set_editor_property("intensity",7.8)
    sun_c.set_editor_property("light_color",ue.Color(255,222,182,255))
    sky=spawn(ue.SkyLight,"Sky light",(0,0,4000)).get_component_by_class(ue.SkyLightComponent)
    sky.set_mobility(ue.ComponentMobility.MOVABLE)
    sky.set_editor_property("real_time_capture",True)
    sky.set_editor_property("intensity",1.2)
    fog=spawn(ue.ExponentialHeightFog,"Valley haze",(0,0,-250)).get_component_by_class(ue.ExponentialHeightFogComponent)
    fog.set_editor_property("fog_density",0.011)
    fog.set_editor_property("start_distance",6100.)
    fog.set_editor_property("fog_height_falloff",.16)
    fog.set_editor_property("fog_max_opacity",.69)
    for idx,(p,power,radius,col) in enumerate([
        ((15.45,111.26,1.55),42,460,(255,124,44)),
        ((11.44,114.47,2.43),48,680,(255,206,134)),
        ((56,84.3,9.34),135,1270,(255,186,105)),
        ((58,73.55,7.18),92,1280,(154,195,255)),
        ((52,78.44,5.7),81,980,(255,190,112)),
        ((-8.76,-176.3,3.7),7,540,(255,195,118)),
        ((3.55,191,5.8),160,1100,(255,190,103))
    ]):
        point=spawn(ue.PointLight,"Lamp %02d"%(idx+1),world(p)).get_component_by_class(ue.PointLightComponent)
        point.set_mobility(ue.ComponentMobility.MOVABLE)
        point.set_editor_property("intensity",float(power))
        point.set_editor_property("attenuation_radius",float(radius))
        point.set_editor_property("light_color",ue.Color(*col,255))

def cameras():
    result=[]
    shots=[
        ("01_Avenue",(-.72,90.35,2.45),(1,202,24),84.35),
        ("02_Roofs",(-39,36,24.5),(-4,158,38),84.35),
        ("03_Farm",(-29,296.5,6.9),(-34,332,16.7),84.35),
        ("04_NorthGate",(-29,318,13),(-1,221,14.5),74),
        ("05_Harbour",(4.1,-168,2.59),(-7,-178.5,3.26),90),
        ("06_Bakery",(9.16,113.69,1.79),(13.9,112.65,1.65),80),
        ("07_Nave",(55.65,72.5,2.05),(56,85,5.9),85),
        ("08_Skyline",(-112,449,123),(-8,236,55),85),
        ("09_EastQuay",(7.3,-176.49,5.43),(15.4,-186.03,2.04),76),
        ("10_Rampart",(-39,218.5,57.9),(36,94.2,13.5),81),
        ("11_NorthObservatory",(0,217,52.1),(116,705,185),86),
        ("12_EastSkyCitadel",(215,0,52.1),(685,100,167),86),
        ("13_SouthStarHall",(0,-217,52.1),(-110,-702,160),86),
        ("14_WestAqueduct",(-216,0,52.1),(-685,80,125),86)
    ]
    for label,p,q,fov in shots:
        view=ue.MathLibrary.find_look_at_rotation(ue.Vector(*world(p)),ue.Vector(*world(q)))
        camera=spawn(ue.CameraActor,"WC_"+label,world(p),view,"Cameras")
        camera.get_component_by_class(ue.CameraComponent).set_editor_property("field_of_view",float(fov))
        result.append(camera)
    spawn(ue.PlayerStart,"Start at Market",world((0,94.3,1.5)),folder="Start")
    actors.set_selected_level_actors([])
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(result[0].get_actor_location(),result[0].get_actor_rotation())
    return [c.get_actor_label() for c in result]

def main():
    started=time.monotonic()
    for f in INPUTS:
        if not (ASSETS/f).is_file():raise FileNotFoundError(ASSETS/f)
    if elib.does_asset_exist(LEVEL) or elib.list_assets(ROOT,recursive=True,include_folder=False):
        raise RuntimeError("Existing generated content found. Build in a fresh copy of the project.")
    for suffix in ("/Meshes","/Materials"):
        elib.make_directory(ROOT+suffix)
    if not levels.new_level(LEVEL):
        raise RuntimeError("Cannot create level "+LEVEL)
    stats={}
    for f in INPUTS:
        place_file(ASSETS/f,stats)
    lighting()
    stats["cameras"]=cameras()
    if not levels.save_current_level():
        raise RuntimeError("Level save failed")
    stats["seconds"]=round(time.monotonic()-started,1)
    stats["engine"]=ue.SystemLibrary.get_engine_version()
    out=PROJECT/"Saved"/"WindwardBuild.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(stats,ensure_ascii=False,indent=2),"utf8")
    ue.log("Windward build complete, {} s".format(stats["seconds"]))

main()

