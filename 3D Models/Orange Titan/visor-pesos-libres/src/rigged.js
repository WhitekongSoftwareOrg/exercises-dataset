import * as THREE from 'three';

export const rigVertexShader = `
attribute vec4 boneIndex, boneWeight;
attribute vec3 surfaceOffset, normalOffset;
attribute vec4 shadeA, shadeB;
attribute float ambientA, ambientB, kind;
uniform vec4 jointReal[64], jointDual[64];
uniform float shadowMix;
varying vec3 P, N;
varying vec4 light;
varying float ao, matID;

vec3 rotateVector(vec4 q, vec3 point) {
    return point + 2. * cross(q.xyz, cross(q.xyz, point) + q.w * point);
}
void main() {
    vec4 reference = jointReal[int(boneIndex.x)];
    vec4 real = vec4(0.), dual = vec4(0.);
    for (int i = 0; i < 4; i++) {
        int joint = int(boneIndex[i]);
        vec4 part = jointReal[joint];
        float weight = boneWeight[i] * (dot(part, reference) < 0. ? -1. : 1.);
        real += part * weight;
        dual += jointDual[joint] * weight;
    }
    float invLength = 1. / max(.0001, length(real));
    real *= invLength;
    dual *= invLength;
    vec3 translation = 2. * (real.w * dual.xyz - dual.w * real.xyz + cross(real.xyz, dual.xyz));
    P = rotateVector(real, position * .0001) + translation + surfaceOffset * .0001;
    N = normalize(normalize(rotateVector(real, normal)) + normalOffset * .0001);
    light = mix(shadeA, shadeB, shadowMix) / 31.;
    ao = mix(ambientA, ambientB, shadowMix) / 31.;
    matID = kind;
    gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.);
}`;

function reader(bytes) {
    let offset = 0;
    return (Type, length) => {
        const size = Type.BYTES_PER_ELEMENT * length;
        if (offset + size > bytes.byteLength) throw Error('Datos incompletos');
        const result = new Type(bytes.slice(offset, offset + size).buffer);
        offset += size;
        return result;
    };
}

function readMesh(read) {
    const [count, indexCount] = read(Uint32Array, 2);
    return {
        count, indices: read(Uint32Array, indexCount), kind: read(Uint8Array, count),
        position: read(Int16Array, count * 3), normal: read(Int8Array, count * 3),
        boneIndex: read(Uint8Array, count * 4), boneWeight: read(Uint8Array, count * 4)
    };
}

const sharedMeshes = new Map();
export async function readRig(key, meta, unzip) {
    const name = meta.base || 'titan-base.bin';
    if (!sharedMeshes.has(name)) {
        const loading = unzip(name).then(bytes => readMesh(reader(bytes)))
            .catch(error => { sharedMeshes.delete(name); throw error; });
        sharedMeshes.set(name, loading);
    }
    const [base, clip] = await Promise.all([sharedMeshes.get(name), unzip('ej-' + key + '.bin')]);
    const read = reader(clip);
    const gear = readMesh(read);
    const count = base.count + gear.count;
    const frameCount = (meta.steps + 1) * meta.clipCount;
    const palette = read(Float32Array, frameCount * meta.bones * 8);
    const shadows = [];
    const previous = new Uint8Array(count * 5);
    for (let frame = 0; frame < (meta.steps / 4 + 1) * meta.clipCount; frame++) {
        const delta = read(Uint8Array, previous.length);
        const light = new Uint8Array(count * 4);
        for (let i = 0; i < previous.length; i++) previous[i] += delta[i];
        for (let i = 0; i < count; i++) {
            for (let c = 0; c < 4; c++) light[4*i+c] = previous[c*count+i];
        }
        shadows.push({light, ambient: previous.slice(4*count)});
    }
    let correction;
    if (meta.corrective) {
        const get = reader(await unzip(meta.corrective));
        const [size, steps] = get(Uint32Array, 2);
        const vertices = get(Uint32Array, size);
        const offsets = get(Int16Array, 6 * size * steps * meta.clipCount);
        correction = {vertices, steps, offsets};
    }
    return {meta, base, gear, count, palette, shadows, correction};
}

export function rigGeometry(data) {
    const {base, gear, count} = data;
    const geometry = new THREE.BufferGeometry();
    function join(key) {
        const result = new base[key].constructor(base[key].length + gear[key].length);
        result.set(base[key]);
        result.set(gear[key], base[key].length);
        return result;
    }
    const indices = join('indices');
    for (let i = base.indices.length; i < indices.length; i++) indices[i] += base.count;
    geometry.setIndex(new THREE.BufferAttribute(indices, 1));
    for (const [name, size] of Object.entries({position:3,normal:3,kind:1,boneIndex:4,boneWeight:4})) {
        geometry.setAttribute(name, new THREE.BufferAttribute(join(name), size));
    }
    for (const [name,size] of [['shadeA',4],['shadeB',4],['ambientA',1],['ambientB',1]]) {
        geometry.setAttribute(name, new THREE.BufferAttribute(new Uint8Array(count * size), size).setUsage(THREE.DynamicDrawUsage));
    }
    if (data.correction) {
        for (const name of ['surfaceOffset', 'normalOffset']) {
            geometry.setAttribute(name, new THREE.BufferAttribute(new Int16Array(count*3), 3).setUsage(THREE.DynamicDrawUsage));
        }
    }
    return geometry;
}

export function setRigPhase(mesh, data, phase) {
    const {meta, palette} = data;
    const cycle = Math.min(phase * meta.clipCount, meta.clipCount - 1e-8);
    const side = Math.floor(cycle);
    const pos = (cycle - side) * meta.steps;
    const frame = Math.min(Math.floor(pos), meta.steps - 1);
    const fraction = pos - frame;
    const start = (side * (meta.steps+1) + frame) * meta.bones * 8;
    const uniforms = mesh.material.uniforms;
    for (let i = 0; i < meta.bones; i++) {
        const a = start + i*8, b = a + meta.bones*8;
        let dot = 0;
        for (let j = 0; j < 4; j++) dot += palette[a+j] * palette[b+j];
        const weight = dot < 0 ? -fraction : fraction;
        for (let j = 0; j < 4; j++) {
            uniforms.jointReal.value[i*4+j] = palette[a+j]*(1-fraction) + palette[b+j]*weight;
            uniforms.jointDual.value[i*4+j] = palette[a+4+j]*(1-fraction) + palette[b+4+j]*weight;
        }
    }
    if (data.correction) {
        const {steps, vertices, offsets} = data.correction;
        const key = side * (meta.steps + 1) + frame;
        const amount = (meta.flexion[key] * (1-fraction) + meta.flexion[key+1] * fraction) * (steps-1);
        const sample = Math.min(steps-2, Math.floor(amount));
        const t = amount - sample;
        const stride = vertices.length * 6;
        const begin = (side * steps + sample) * stride;
        const {surfaceOffset, normalOffset} = mesh.geometry.attributes;
        for (let i=0; i<vertices.length; i++) {
            for (let c=0; c<3; c++) {
                const j = begin + i*6 + c, dst = 3*vertices[i] + c;
                surfaceOffset.array[dst] = Math.round(offsets[j]*(1-t) + offsets[j+stride]*t);
                normalOffset.array[dst] = Math.round(offsets[j+3]*(1-t) + offsets[j+3+stride]*t);
            }
        }
        surfaceOffset.needsUpdate = normalOffset.needsUpdate = true;
    }
    const first = side * (meta.steps/4+1) + Math.floor(frame/4);
    uniforms.shadowMix.value = pos/4 - Math.floor(frame/4);
    if (mesh.userData.shadow === first) return;
    mesh.userData.shadow = first;
    for (const [key,index,field] of [['shadeA',first,'light'],['shadeB',first+1,'light'],['ambientA',first,'ambient'],['ambientB',first+1,'ambient']]) {
        const attribute = mesh.geometry.attributes[key];
        attribute.array.set(data.shadows[index][field]);
        attribute.needsUpdate = true;
    }
}
