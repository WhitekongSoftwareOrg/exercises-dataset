"""Measure the exported arm sections and support contacts, independent of the camera."""
import json, gzip, struct
import numpy as np
from scipy.spatial import ConvexHull
from animate import D, BASE, neutral, make, body_mesh, lunge
from check_incline import frames, check as check_fly
from check_presses import check
from check_bench import bench
from check_standing import check as check_standing
from rig import F, unit


def profile(key):
    # Equivalent radius of a 16 mm slice of the upper arm in humeral space.
    x, y, z = neutral['p'].T
    steps = 48 if key == '2137' else 32
    profiles = []
    for i, (p, _) in enumerate(frames(key)):
        if i > steps // 2:
            break
        body, _ = make(key, 'dumbbell', i/steps)
        radii = []
        for side, sign in [('L', 1), ('R', -1)]:
            sh = body.bonehead('Brazo.' + side)
            axis = unit(body.bonehead('Antebrazo.' + side) - sh)
            lateral = unit(np.cross(F, axis))
            plane = np.column_stack([lateral, np.cross(axis, lateral)])
            pts = p[:len(x)][(x*sign > .166) & (z > 1.17) & (z < 1.53)] - sh
            h = pts @ axis
            for offset in (.10, .132, .16):
                q = pts[abs(h - offset) < .008] @ plane
                section = ConvexHull(q[np.linalg.norm(q, axis=1) < .114])
                radii.append(np.sqrt(section.volume / np.pi) * 1000)
        profiles.append(radii)
    spread = np.ptp(profiles, axis=0)
    print(key, 'radius range in mm', spread.round(2), flush=True)
    assert spread.max() < 5
    assert np.min(profiles) > 61


def rig_surface(key):
    meta = json.loads((D/(key + '.json')).read_text())
    raw = gzip.decompress((D/meta['corrective']).read_bytes())
    size, steps = struct.unpack_from('<II', raw)
    assert steps == meta['steps']//2+1
    ids = np.frombuffer(raw, '<u4', size, 8)
    assert np.min(neutral['p'][ids, 2]) > 1.15
    a = np.frombuffer(raw, '<i2', offset=8+4*size).reshape(steps, size, 6)
    assert np.max(abs(a[:, :, :3])) < 1000
    assert meta['flexion'] == meta['flexion'][::-1]


if __name__ == '__main__':
    for key in ('2137','1457','0405','0426'):
        profile(key)
    for key in ('2137','1457','0405','0426','0047','0314','0289'):
        check(key)
    for key in ('0454','0574'):
        rig_surface(key)
    bench('0454')
    check_standing('0574')
    check_standing('0099')
    rack = body_mesh('0099')[0]['p']
    gap = np.linalg.norm(rack[abs(rack[:,0]) < .31,1:]-lunge.BAR[1:], axis=1).min()-.017
    assert 0 < gap < .003
    check_fly('0319')
