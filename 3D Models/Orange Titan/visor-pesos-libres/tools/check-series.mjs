import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {seriesFor} from '../src/series.js';
const catalog = JSON.parse(readFileSync(new URL('../src/catalog.json', import.meta.url)));
const fade = ['0423', '0333', '0323', '0372', '0292'];
const prepared = ['0410', '0054', '0099'];
for (const row of catalog) {
    const plan = seriesFor(row);
    if (![...fade, ...prepared, '0064'].includes(row.id)) {
        assert.equal(plan, null, row.id);
        continue;
    }
    const {sample, duration} = plan;
    assert.ok(row.unilateral && duration > row.duration);
    assert.deepEqual(sample(1), sample(0));
    const steps = 6000;
    for (let side = 0; side < 2; side++) {
        const labels = [];
        let cuts = 0;
        let last = sample(side/2);
        for (let i=0; i<steps; i++) {
            const curr = sample((side+i/steps)/2);
            const {label, position, veil} = curr;
            assert.ok(position>=0 && position<1 && veil>=0 && veil<=1);
            const limb = Math.floor(position*2);
            if (label.includes('Rep.')) {
                assert.equal(limb,side);
                assert.equal(veil,0);
                if (labels.at(-1)!==label) labels.push(label);
            }
            if (limb!==Math.floor(last.position*2)) {
                assert.equal(last.veil,1);
                assert.equal(veil,1);
                cuts++;
            }
            last=curr;
        }
        assert.equal(cuts,fade.includes(row.id)?1:0);
        const firstRight = ['0333','0372'].includes(row.id);
        const name = (side === 0) === firstRight ? 'Derecha' : 'Izquierda';
        assert.deepEqual(labels,[1,2,3].map(n=>name+' · Rep. '+n+' de 3'));
    }
    console.log(row.id,duration.toFixed(1)+' s');
}
// Verify the six dips of each Bulgarian split squat.
for (const id of ['0410','0099']) {
    const {flexion, steps} = JSON.parse(readFileSync(new URL('../dist/assets/'+id+'.json', import.meta.url)));
    const squat = seriesFor(catalog.find(row=>row.id===id));
    let down = false;
    const dips = [];
    for(let i=0;i<2400;i++){
        const {position, label} = squat.sample(i/2400);
        const side = Math.floor(2*position);
        const depth = flexion[side*(steps+1)+Math.round((position*2-side)*steps)];
        if (depth>.98 && !down) { dips.push(label); down=true; }
        if (depth<.01) down=false;
    }
    assert.equal(dips.length,6);
    assert.equal(new Set(dips).size,6);
}
