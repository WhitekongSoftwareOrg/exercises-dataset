"""Regression checks for the press, dumbbell row and split squat revisions."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from animate import D, BASE, NAMES, skin, body_mesh, press_paths, make, geo
from check_arms import clearance
from check_standing import check as check_standing
from supported_row import PAD


def shaft_gap(points, gear, ez):
    rotation, center = gear.groups['barra']
    x, y, z = ((points - center) @ rotation).T
    if not ez:
        return np.hypot(y, z).min() - .017
    x = abs(x)
    path = [(0, .012), (.073, .012), (.156, -.044), (.316, .044), (.394, 0), (.62, 0)]
    gap = np.inf
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        dx, dz = x1 - x0, z1 - z0
        u = np.clip(((x-x0)*dx + (z-z0)*dz)/(dx*dx + dz*dz), 0, 1)
        gap = min(gap, np.sqrt((x-x0-u*dx)**2 + y**2 + (z-z0-u*dz)**2).min() - .016)
    return gap


def check(key):
    primary = skin['bones'][:, 0]
    trunk = ('Muslo', 'Pech', 'Lumbar', 'Pelvis', 'Pierna', 'Cabeza',
             'Cuello', 'Clavicula', 'Escápula', 'Pie', 'DedosPie')
    core = np.isin(primary, [j for j, name in enumerate(NAMES) if name.startswith(trunk)])
    core |= geo['kind'] == 2
    if key == '0292':
        core = core[body_mesh(key)[1]['bones'][:, 0] != NAMES.index('puño.R')]
    meta = json.loads((D/(key+'.json')).read_text())
    steps = len(meta['frames']) - 1
    assert meta['reverseReturn'] and steps % 2 == 0
    assert all((D/name).stat().st_size == size for name, size in meta['chunks'])
    last = None
    gap = np.inf
    for i in range(steps//2 + 1):
        body, gear = make(key, '', i/steps)
        pts = np.load(BASE/key/f'{i}.npz')['p']
        assert np.isfinite(pts).all()
        p = pts[:len(core)][core]
        if key == '0292':
            palm = gear.first['palma'][0][0] + body.wrists['R']
            assert abs(palm[:, 2].min() - PAD) < .001
            assert abs(p[:, 2].min()) < .002
            shin = p[(p[:, 0] < -.04) & (p[:, 1] > -.04)]
            for region in (shin[shin[:, 1] < .15], shin[shin[:, 1] > .40]):
                assert abs(region[:, 2].min() - PAD) < .003
        if last:
            for joint in ('Brazo.L', 'Antebrazo.L', 'Pronación.L', 'Mano.L', 'Deltoides.L'):
                delta = Rotation.from_matrix(body.rot[joint] @ last.rot[joint].T)
                assert np.rad2deg(delta.magnitude()) < 25, (key, joint, i)
        last = body
        if 'barra' in gear.groups:
            gap = min(gap, shaft_gap(p, gear, key == '1748'))
        else:
            gap = min(gap, clearance(p, gear))
    assert 0 < gap < np.inf, (key, gap)
    print(key, 'minimum sampled clearance (mm)', round(gap*1000, 2), flush=True)


if __name__ == '__main__':
    for key in sorted(press_paths.CLIPS):
        check(key)
    for key in ('0099', '0574', '0851'):
        check_standing(key)
    split = [json.loads((D/(k+'.json')).read_text()) for k in ('0099', '0410')]
    for field in ('duration', 'clipCount', 'steps', 'corrective', 'flexion'):
        assert split[0][field] == split[1][field], field
