"""render settings for the film: linear multilayer EXR with a mist pass"""
from common import *
def setup(w, h, spp, thr=.03, threads=0, blur=True):
    S = bpy.context.scene; cycles(w, h, spp, thr, threads); C = S.cycles; r = S.render; C.max_bounces = 4; C.diffuse_bounces = 1; C.glossy_bounces = 3; C.transparent_max_bounces = 24; C.sample_clamp_indirect = 4.; C.use_light_tree = False; C.filter_width = 1.2
    C.volume_biased = True; C.volume_step_rate = 1.5; C.volume_max_steps = 128; C.use_animated_seed = True; C.denoising_prefilter = 'ACCURATE'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    vl = S.view_layers[0]; vl.use_pass_mist = True; m = S.world.mist_settings; m.start = 0; m.depth = 300.; m.falloff = 'LINEAR'
    r.use_motion_blur = blur; r.motion_blur_shutter = .5; r.fps = 24
    i = r.image_settings
    if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE'
    i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'DWAA'
def shoot(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
