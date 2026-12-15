import catalog from './catalog.json';
export const entries = new Map(catalog.map(row => [row.id, row]));
const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const byName = [...catalog].sort((a,b) => a.name.localeCompare(b.name, 'es'));
export function library(selectExercise) {
    const nav = document.querySelector('#exercises');
    const search = document.querySelector('#search');
    const equipment = document.querySelector('#equipment');
    const counter = document.querySelector('#count');
    let active;
    const buttons = byName.map(row => {
        const button = document.createElement('button');
        const name = document.createElement('span'), tag = document.createElement('small');
        name.textContent = row.name;
        tag.textContent = row.equipment + ' · ' + row.id;
        button.dataset.id = row.id;
        button.append(name, tag);
        button.onclick = () => { selectExercise(row.id); document.body.classList.remove('drawer'); };
        nav.append(button);
        return {button, row, terms:normalize([row.id,row.name,...row.aliases,...row.rows].join(' '))};
    });
    function filter() {
        const terms = normalize(search.value).trim().split(/\s+/);
        let count = 0;
        for (const {button,row,terms: text} of buttons) {
            button.hidden = !(terms.every(term => text.includes(term)) && (!equipment.value || equipment.value === row.equipment));
            if (!button.hidden) count++;
        }
        counter.textContent = count + (count===1?' ejercicio':' ejercicios');
        document.querySelector('#empty').hidden = count !== 0;
    }
    search.oninput = equipment.onchange = filter;
    document.querySelector('#menu').onclick = () => { document.body.classList.add('drawer'); search.focus(); };
    document.querySelector('#close-library').onclick = () => document.body.classList.remove('drawer');
    filter();
    return key => {
        active = entries.get(key);
        for (const {button,row} of buttons) button.setAttribute('aria-pressed',String(row.id===key));
        document.querySelector('#exercise-name').textContent = active.name;
        document.querySelector('#exercise-meta').textContent = [active.id,active.equipment,active.unilateral?'Unilateral':'Bilateral',active.compound?'Compuesto':null].filter(Boolean).join(' · ');
        document.querySelector('#rows').textContent = (active.rows.length>1?'Filas ':'Fila ') + active.rows.join(', ') + ' del catálogo';
        document.querySelector('#menu').setAttribute('aria-label','Abrir lista de ejercicios');
    };
}
