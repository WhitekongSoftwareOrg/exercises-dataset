// Map the viewer clock to the original two-sided clips. Body, equipment and
// shadows share this clock. No vertex interpolation between opposite poses.
const repetitions = 3;
const fadeSeconds = 1.2;
const cutBetweenSides = new Set(['0423', '0323', '0333', '0372', '0292']);

export function seriesFor(row) {
    const half = row.duration / 2;
    // These two Blender sequences begin with the weight in the right hand.
    const firstRight = row.id === '0333' || row.id === '0372';
    let rep, rest = 0, fade = 0;
    if (cutBetweenSides.has(row.id)) {
        rep = half;
        fade = fadeSeconds;
    } else if (row.id === '0064') {
        // Both hands return to the bar before the next row.
        rep = half;
    } else if (['0410','0099','0054'].includes(row.id)) {
        // Two reps followed by a step to the opposite stance in the source.
        rest = row.id === '0054' ? 2 : 2.4;
        rep = (half - rest) / 2;
    } else return null;

    const work = repetitions * rep;
    const span = work + rest + fade;
    return {
        duration: span * 2,
        sample(phase) {
            const cycle = phase === 1 ? 0 : phase * 2;
            let side = Math.floor(cycle);
            const time = (cycle - side) * span;
            const elapsed = time;
            let local, veil = 0, count = null;
            if (elapsed < work) {
                const index = Math.floor(elapsed / rep);
                const within = elapsed - index * rep;
                count = index + 1;
                if (rest) {
                    // Replay the first rep, then let the second lead into the step.
                    local = (within + (index === repetitions - 1 ? rep : 0)) / half;
                } else local = within / rep;
            } else if (fade) {
                // Both stances are still while changing hands. Hide the cut
                // even at double playback speed, including the loop boundary.
                const t = (elapsed - work) / fade;
                const f = Math.min(1, Math.min(t, 1 - t) / .42);
                veil = f * f * (3 - 2 * f);
                if (t >= .5) side = 1 - side;
                local = 0;
            } else {
                local = 1 - (span - time) / half;
            }
            const position = (side + Math.max(0, Math.min(local, 1 - 1e-8))) / 2;
            const limb = (side === 0) === firstRight ? 'Derecha' : 'Izquierda';
            const label = count ? `${limb} · Rep. ${count} de ${repetitions}` :
                'Cambio de lado';
            return {position, label, veil};
        }
    };
}
