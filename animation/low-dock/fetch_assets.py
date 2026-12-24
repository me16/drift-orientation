"""Download everything the film is built from into work/ (about 2 GB). All of it is CC0, except the CMU motion capture, which is free to use with credit."""
import io, json, os, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('LOWDOCK_WORK', HERE+'/work'); os.makedirs(W+'/dl', exist_ok=True)
MODELS = 'concrete_road_barrier old_gas_mask overhead_crane hanging_industrial_lamp Barrel_01 Barrel_02 barrel_03 wooden_military_crate plastic_crate_01 trashbag portable_generator hand_truck utility_box_01 metal_trash_can exterior_aircon_unit security_camera_01 modular_fire_escape modular_electricity_poles rollershutter_window_01 rollershutter_window_02 rollershutter_window_03 steel_frame_shelves_02 Television_01 television_02 metal_stool_01 metal_stool_02 modular_airduct_rectangular_01 security_light WetFloorSign_01 russian_food_cans_01 wine_bottles_01 modular_factory_facade plastic_monobloc_chair_01 power_box_01 CoffeeCart_01 street_rat covered_car modular_street_seating bar_chair_round_01 cardboard_box_01 plastic_crate_02 plastic_crate_03 caged_hanging_light security_camera_02 boombox modular_pipes_plastic_01 water_manhole_cover industrial_pastic_container tool_cart worn_metal_rack circuit_board steel_frame_shelves_01 propane_tank'.split()
TEX = 'rusty_painted_metal rusty_metal_04 green_metal_rust blue_metal_plate metal_grate_rusty concrete_wall_008 hangar_concrete_floor damaged_concrete_floor painted_metal_shutter leather_white terry_cloth fabric_leather_02 brown_leather denim_fabric knitted_fleece poly_wool_herringbone metal_plate rusty_corrugated_iron box_profile_metal_sheet leather_red_03 worn_asphalt large_grey_tiles rusty_metal_shutter anti_skid_tiles metal_plate_02 leather_red_02 square_tiled_wall long_white_tiles rubber_tiles asphalt_04 fabric_leather_01 rusty_metal_sheet peeling_painted_wall smooth_concrete_floor'.split()
PACKS = ('makehuman_system_assets/makehuman_system_assets_cc0', 'pants01/pants01_cc0', 'shirts01/shirts01_cc0', 'skins02/skins02_cc0', 'suits02/suits02_cc0')
CLIPS = '105_33 104_19 139_05 139_09 128_09 90_18 91_10 91_33 105_31 105_18 105_12 104_28 08_01'.split()
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'low-dock-fetch/1.0'}), timeout=120).read()
def save(j):
    u, p = j; p = f'{W}/dl/{p}'
    if os.path.exists(p): return
    b = get(u); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
jobs = [(f'https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/{int(c.split("_")[0]):03d}/{c}.bvh', f'bvh/{c}.bvh') for c in CLIPS]
with ThreadPoolExecutor(12) as ex:
    for n, f in ex.map(lambda n: (n, json.loads(get('https://api.polyhaven.com/files/'+n))), MODELS+TEX):
        if n in MODELS:
            b = f['blend']['2k' if n in ('old_gas_mask', 'concrete_road_barrier') else '1k']['blend']; jobs += [(b['url'], f'm/{n}/{n}.blend')]+[(v['url'], f'm/{n}/{k}') for k, v in b.get('include', {}).items()]
        else:
            for k in f:
                if k.lower() in ('diffuse', 'rough', 'nor_gl', 'ao', 'metal', 'displacement', 'arm'): q = f[k].get('2k', {}); u = q.get('jpg') or q.get('png'); jobs += [(u['url'], f't/{n}/{k.lower()}.'+u['url'].split('.')[-1])] if u else []
    list(ex.map(save, jobs))
for p in PACKS: zipfile.ZipFile(io.BytesIO(get(f'https://files.makehumancommunity.org/asset_packs/{p}.zip'))).extractall(W+'/dl/mh')
zipfile.ZipFile(io.BytesIO(get('https://codeload.github.com/makehumancommunity/mpfb2/zip/refs/heads/master'))).extractall(W+'/mpfb')
# the MPFB add-on, packed from the same source and installed into Blender's user extensions
src = next(os.path.join(W, 'mpfb', d, 'src/mpfb') for d in os.listdir(W+'/mpfb') if d.startswith('mpfb2')); z = W+'/mpfb/mpfb_ext.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as o:
    for r, _, fs in os.walk(src):
        for f in fs: o.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), src))
import bpy; bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True)
# V'an's skin scan has a black eye baked in: cover it with the other side of the face
import numpy as np; from PIL import Image
f = W+'/dl/mh/skins/mindfront_aksel_skin/Aksel_Skin_diffuse.png'; a = np.array(Image.open(f).convert('RGB')).astype(float); k = 2048/900; Y, X = np.mgrid[0:2048, 0:2048]
m = np.clip(1.25-np.hypot((X-762*k)/(40*k), (Y-424*k)/(44*k)), 0, .3)/.3; b = a[np.clip(np.round(2*464.3*k-Y), 0, 2047).astype(int), X]; Image.fromarray((a*(1-m[..., None])+b*m[..., None]).astype(np.uint8)).save(f)
