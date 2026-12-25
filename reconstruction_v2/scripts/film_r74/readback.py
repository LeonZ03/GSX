"""Check the saved studio file, camera cuts, badge, keyframed parts and end title."""
from pathlib import Path
import json,bpy,hashlib
from mathutils import Vector
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_r74'
s=bpy.context.scene
assert Path(bpy.data.filepath).name=='GSX250R_Studio.blend' and s.get('Source revision')=='r74'
assert s.render.fps==24 and (s.frame_start,s.frame_end)==(1,576)
assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
assert not any(o.name.startswith('R70_Print_')for o in bpy.data.objects)
assert 'COL_R70_Enamel' not in bpy.data.materials
p=s.objects['LicensePlate']
assert p.data.materials[1].name=='Studio | Suzuki enamel'
tex=next(n.image for n in p.data.materials[1].node_tree.nodes if n.type=='TEX_IMAGE')
assert tex.name=='Suzuki_Plate.png' and tex.packed_file
art=V.parent/'exports'/'GSX250R_Suzuki_Plate'/'Suzuki_Plate.png'
assert hashlib.sha256(tex.packed_file.data).digest()==hashlib.sha256(art.read_bytes()).digest()
assert len([o for o in s.objects if o.type=='CAMERA'])==7
assert len(s.timeline_markers)==7
assert not [i.name for i in bpy.data.images if i.users and i.source=='FILE' and not i.packed_file]
collection=bpy.data.collections['Motion | Modules']
groups=list(collection.objects)
assert len(groups)==34
movers=[o for o in s.objects if o.parent in groups]
assert len(movers)==479
originals=json.loads((W/'objects.json').read_text(encoding='utf8'))
current=[o for o in s.objects if o.type=='MESH' and not o.name.startswith('Cyclorama')]
assert sum(len(o.data.loops)-len(o.data.polygons)*2 for o in current)==sum(item[1]for item in originals.values())
assert all(o.name.split('.port')[0].split('.starboard')[0] in originals for o in current)
assert set(originals)=={o.name.split('.port')[0].split('.starboard')[0] for o in current}
summary={'frames':s.frame_end,'fps':s.render.fps,'objects_from_r74':len(originals),'film_meshes':len(current),
 'modules':len(groups),'animated_meshes':len(movers),'packed_images':sum(1 for i in bpy.data.images if i.packed_file),
 'artwork':tex.name,'samples':s.cycles.samples,'file':Path(bpy.data.filepath).name,'start_frame':s.frame_current}
s.frame_set(1)
rest={o.name:o.matrix_world.copy() for o in movers}
summary['shots']={}
title=bpy.data.collections['Titles | Vector lettering']
cuts=[1,49,145,193,241,289,481]
for f in range(1,577):
    s.frame_set(f)
    j=max(i for i,b in enumerate(cuts) if f>=b)
    assert s.camera.name.startswith(f'{j+1:02d} / '),(f,s.camera.name)
    if f in cuts:summary['shots'][f]=s.camera.name
    assert all(v.rotation_quaternion.magnitude>.9 for v in [s.camera])
    if f in (1,288,289,480,481,576):
        assert all(o.matrix_world==rest[o.name] for o in movers)
    if f==380:
        assert all(o.location.length>.1 for o in groups)
        assert all((o.matrix_world.translation-rest[o.name].translation).length>.1 for o in movers)
    if f==240:assert p.visible_get() and not p.hide_render
    if f<519:assert all(obj.hide_render for obj in title.objects if obj.type=='CURVE')
    if f>=544:assert not any(obj.hide_render for obj in title.objects if obj.type=='CURVE')
src=V/'model_history'/'GSX250R.blend'
summary['source_sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
assert summary['source_sha256']==s['Source hash']
summary['file_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
(W/'readback.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print('STUDIO READBACK',summary,flush=True)
