"""Capture the generated cameras in a DX12 Unreal Editor viewport."""
from pathlib import Path
import json
import time
import traceback
import unreal as ue

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved" / "WindwardShots"
LEVEL = "/Game/Windward/City"

class Capture:
    def __init__(self):
        self.levels=ue.get_editor_subsystem(ue.LevelEditorSubsystem)
        if not self.levels.load_level(LEVEL):
            raise RuntimeError("Load failed for "+LEVEL)
        actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
        self.cameras=sorted([a for a in actors.get_all_level_actors()
            if isinstance(a,ue.CameraActor) and a.get_actor_label().startswith("WC_")],
            key=lambda c:c.get_actor_label())
        receipt=ROOT/"Saved"/"WindwardBuild.json"
        if not self.cameras:
            raise RuntimeError("No WC_ camera actors found")
        if receipt.is_file():
            expected=json.loads(receipt.read_text("utf8"))["cameras"]
            if [c.get_actor_label() for c in self.cameras] != sorted(expected):
                raise RuntimeError("Camera names differ from WindwardBuild.json")
        self.world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
        actors.set_selected_level_actors([])
        bias=[-.15,.78,.31,.48,.28,.12,-.25,.67,.54,.73,.8,.88,1.,1.]
        for i,camera in enumerate(self.cameras):
            comp=camera.get_component_by_class(ue.CameraComponent)
            pp=comp.get_editor_property("post_process_settings")
            for name,val in (("auto_exposure_bias",bias[i]),("bloom_intensity",.125),
                            ("vignette_intensity",.24),("motion_blur_amount",0.)):
                pp.set_editor_property("override_"+name,True)
                pp.set_editor_property(name,val)
            comp.set_editor_property("post_process_settings",pp)
            comp.set_editor_property("post_process_blend_weight",1.)
        self.meta={"exposure_bias":bias,"engine":ue.SystemLibrary.get_engine_version(),"level":LEVEL,"cameras":[]}
        required={"r.RayTracing":1, "r.Lumen.HardwareRayTracing":1,
                  "r.DynamicGlobalIlluminationMethod":1, "r.ReflectionMethod":1}
        self.meta["requested_cvars"]={k:ue.SystemLibrary.get_console_variable_int_value(k) for k in required}
        if self.meta["requested_cvars"] != required:
            raise RuntimeError("DXR / hardware Lumen settings unavailable. Check Saved/Logs.")
        for command in ("t.IdleWhenNotForeground 0","r.ScreenPercentage 100","r.AntiAliasingMethod 4","r.Shadow.Virtual.Enable 1",
                        "r.RayTracing.Shadows 1","r.Lumen.HardwareRayTracing.LightingMode 2"):
            ue.SystemLibrary.execute_console_command(self.world,command)
        self.meta["renderer"]={k:ue.SystemLibrary.get_console_variable_int_value(k) for k in (
            "r.RayTracing.Shadows","r.RayTracing.Culling","r.Lumen.HardwareRayTracing.LightingMode",
            "r.AntiAliasingMethod","r.Shadow.Virtual.Enable")}
        OUT.mkdir(parents=True,exist_ok=False)
        self.i=0
        self.task=None
        self.started=time.monotonic()
        self.in_tick=False
        self.prepare()
        self.handle=ue.register_slate_post_tick_callback(self.tick)
        ue.EditorPythonScripting.set_keep_python_script_alive(True)

    def prepare(self):
        c=self.cameras[self.i]
        ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(c.get_actor_location(),c.get_actor_rotation())
        self.dest=OUT/("Shot_%02d.png"%(self.i+1))
        self.frames=0
        self.ready=time.monotonic()+(35 if not self.i else 3.5)

    def finish(self):
        ue.unregister_slate_post_tick_callback(self.handle)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)

    def tick(self,delta_time):
        # The screenshot helper can flush Slate and re-enter our callback.
        if self.in_tick:return
        self.in_tick=True
        try:
            self.advance()
        finally:
            self.in_tick=False

    def advance(self):
        try:
            if time.monotonic()-self.started > 1800:
                raise TimeoutError("Screenshot pass exceeded 30 minutes")
            self.frames+=1
            if self.task is None:
                if self.frames<36 or time.monotonic()<self.ready:return
                if self.i==0:ue.AutomationLibrary.finish_loading_before_screenshot()
                self.task=ue.AutomationLibrary.take_high_res_screenshot(
                    1920,1080,self.dest.as_posix(),camera=self.cameras[self.i],
                    mask_enabled=False,capture_hdr=False,delay=1.,force_game_view=True)
                self.deadline=time.monotonic()+160.
                return
            if time.monotonic()>self.deadline:
                raise TimeoutError("No completed image at "+str(self.dest))
            if not self.task.is_task_done() or not self.dest.is_file():return
            with self.dest.open("rb") as f:
                header=f.read(24)
                if len(header)!=24 or header[:8]!=b"\x89PNG\r\n\x1a\n":return
                if int.from_bytes(header[16:20],"big")!=1920 or int.from_bytes(header[20:24],"big")!=1080:
                    raise RuntimeError("Wrong capture dimensions")
                f.seek(-8,2)
                if f.read(4)!=b"IEND":return
            self.meta["cameras"].append(dict(name=self.cameras[self.i].get_actor_label(),file=self.dest.name))
            self.i+=1
            self.task=None
            if self.i==len(self.cameras):
                (OUT/"capture.json").write_text(json.dumps(self.meta,indent=2),"utf8")
                self.finish()
            else:
                self.prepare()
        except Exception:
            ue.log_error(traceback.format_exc())
            self.finish()

_session=Capture()

