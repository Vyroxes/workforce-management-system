'use strict';
const root = document.querySelector('#root');
const dialog = document.querySelector('#dialog');
const notice = document.querySelector('#notice');
const currentDate = new Date();
const period = { year: currentDate.getFullYear(), month: currentDate.getMonth() + 1, day: currentDate.getDate() };
const pages = {report:'Dashboard', employees:'Pracownicy', positions:'Stanowiska', departments:'Działy', schedule:'Grafik', work:'Czas pracy', tasks:'Zadania', absences:'Nieobecności', audit:'Dziennik audytu', profile:'Moje konto'};
const adminPages = ['employees','positions','departments','audit'];
const statusNames = {TODO:'Do wykonania',IN_PROGRESS:'W trakcie',COMPLETED:'Zakończone',CANCELLED:'Anulowane'};
const priorityNames = {LOW:'Niski',MEDIUM:'Średni',HIGH:'Wysoki'};
const absenceNames = {VACATION:'Urlop',SICK_LEAVE:'Zwolnienie',OTHER:'Inna'};
let actor, page, revision = 0, pending = false;
let noticeTimer;
const admin = () => actor?.role === 'ADMIN';

function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
}
function append(parent, ...items) { parent.append(...items); return parent; }
function tell(message) {
    notice.textContent = message;
    notice.hidden = false;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { notice.hidden = true; }, 5000);
}
async function call(name, ...args) {
    const result = await window.pywebview.api.request(name, args);
    if (!result.ok) {
        if (result.expired) { actor = null; showLogin(); }
        throw new Error(result.error);
    }
    return result.data;
}
function button(text, fn, primary = false) {
    const b = el('button', text, primary ? 'primary' : undefined);
    b.type = 'button';
    b.onclick = async () => {
        b.disabled = true;
        try { await fn(); } catch (error) { tell(error.message); }
        finally { b.disabled = false; }
    };
    return b;
}
function select(options, selected) {
    const node = el('select');
    options.forEach(([value, name]) => node.add(new Option(name, value, false, String(value) === String(selected))));
    return node;
}
function input(type, value = '') {
    const node = el('input');
    node.type = type;
    node.value = value ?? '';
    return node;
}
function field(name, control) {
    if (control.type === 'checkbox') {
        return append(el('label', undefined, 'check-field'), control, el('span', name));
    }
    control.setAttribute('aria-label', name);
    return append(el('label', undefined, 'field'), el('span', name), control);
}
function formatDate(value) { return value ? value.replace('T', ' ').slice(0, 16) : '—'; }
function duration(value) {
    const t = Math.floor(Math.abs(value));
    const pad = n => String(n).padStart(2, '0');
    return (value < 0 ? '−' : '') + [Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60].map(pad).join(':');
}
function elapsed(start) { return Math.max(0, (Date.now() - new Date(start).valueOf()) / 1000); }
function localDate(value = new Date()) {
    return new Date(value.getTime() - value.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
function theme(value) {
    localStorage.setItem('appearance', value);
    document.documentElement.dataset.theme = value === 'system' ? (themeMedia.matches ? 'dark' : 'light') : value;
}
const themeMedia = matchMedia('(prefers-color-scheme: dark)');
themeMedia.addEventListener('change', () => theme(localStorage.getItem('appearance') || 'system'));
theme(localStorage.getItem('appearance') || 'system');

function showLogin() {
    revision++;
    if (dialog.open) dialog.close();
    const form = el('form', undefined, 'panel');
    const login = input('text'), password = input('password'), remember = input('checkbox');
    login.required = password.required = true;
    login.autocomplete = 'username'; password.autocomplete = 'current-password';
    const submit = el('button', 'Zaloguj', 'primary');
    const error = el('div', undefined, 'error');
    const eye = button('', () => {
        const reveal = password.type === 'password';
        password.type = reveal ? 'text' : 'password';
        eye.setAttribute('aria-pressed', String(reveal));
    });
    eye.className = 'password-toggle';
    eye.setAttribute('aria-label', 'Pokaż hasło');
    eye.setAttribute('aria-pressed', 'false');
    const passwordField = field('Hasło', password);
    append(form, el('h1', 'Zaloguj się'), field('Login', login),
           append(el('div', undefined, 'password'), passwordField, eye),
           field('Zapamiętaj mnie', remember), submit, error);
    form.onsubmit = async event => {
        event.preventDefault(); submit.disabled = true; error.textContent = '';
        try { actor = await call('login', login.value, password.value, remember.checked); showSession(); }
        catch (failure) { error.textContent = failure.message; }
        finally { submit.disabled = false; }
    };
    root.replaceChildren(append(el('div', undefined, 'login'), form));
    login.focus();
}
function edit(title, definitions, save, required = false) {
    if (dialog.open) dialog.close();
    const form = el('form');
    const controls = definitions.map(([key, label, type, value, options]) => {
        const node = options ? select(options, value) : type === 'textarea' ? el('textarea') : input(type, value);
        if (type === 'textarea') node.value = value || '';
        if (type === 'checkbox') node.checked = Boolean(value);
        else if (!['textarea','optional'].includes(type)) node.required = true;
        form.append(field(label, node));
        return [key, type, node];
    });
    const error = el('p', undefined, 'error'), submit = el('button', 'Zapisz', 'primary');
    const menu = el('menu');
    if (!required) menu.append(button('Anuluj', () => dialog.close()));
    menu.append(submit);
    form.append(error, menu);
    form.onsubmit = async event => {
        event.preventDefault(); submit.disabled = true; error.textContent = '';
        try {
            const values = Object.fromEntries(controls.map(([key, type, node]) =>
                [key, type === 'checkbox' ? node.checked : type === 'number' ? Number(node.value) : node.value]));
            await save(values);
            dialog.close();
            await refresh();
        } catch (failure) { error.textContent = failure.message; }
        finally { submit.disabled = false; }
    };
    dialog.oncancel = event => { if (required) event.preventDefault(); };
    dialog.replaceChildren(el('h2', title), form);
    dialog.showModal();
}
function changePassword(required = false) {
    edit('Zmień hasło', [['old','Obecne hasło','password'],['next','Nowe hasło','password'],['confirm','Powtórz hasło','password']], async v => {
        if (v.next !== v.confirm) throw new Error('Hasła muszą być identyczne.');
        actor = await call('password', v.old, v.next);
        if (required) showSession();
    }, required);
}
function showSession() {
    if (!actor) { showLogin(); return; }
    if (actor.mustChangePassword) {
        root.replaceChildren(append(el('div', undefined, 'login'), button('Wróć do logowania', async () => { await call('logout'); actor = null; showLogin(); })));
        changePassword(true);
        return;
    }
    const nav = el('nav');
    Object.entries(pages).filter(([id]) => admin() || !adminPages.includes(id))
        .forEach(([id, name]) => { const b = button(name, () => navigate(id)); b.dataset.page = id; nav.append(b); });
    const brand = append(el('div', undefined, 'brand'), Object.assign(el('img'), {src:'icon.ico', alt:''}), el('span','Workforce'));
    const appearance = select([['system','Systemowy'],['dark','Ciemny'],['light','Jasny']], localStorage.getItem('appearance') || 'system');
    appearance.setAttribute('aria-label','Motyw');
    appearance.onchange = () => theme(appearance.value);
    const account = append(el('div', undefined, 'account'), appearance, el('span', actor.login, 'muted'),
        button('Wyloguj', async () => { await call('logout'); actor = null; showLogin(); }));
    const heading = el('h1'); heading.id = 'heading';
    const view = el('section'); view.id = 'view';
    root.replaceChildren(append(el('div', undefined, 'shell'), append(el('aside'), brand, nav),
        append(el('div', undefined, 'workspace'), append(el('header'), heading, account), view)));
    Object.assign(filter, {employee:'', position:'', department:'', chart:'hours', tasks:admin()?'':'TODO'});
    tableState.clear();
    navigate('report');
}
function navigate(id) {
    if (page !== id && id === 'report') filter.chart = 'hours';
    page = id; revision++;
    document.querySelector('#heading').textContent = pages[id];
    document.querySelectorAll('nav button').forEach(b => b.setAttribute('aria-current', b.dataset.page === id ? 'page' : 'false'));
    document.querySelector('#view').replaceChildren(el('p', 'Wczytywanie…', 'muted'));
    return refresh();
}
async function refresh(quiet = false) {
    if (!actor || actor.mustChangePassword || !page) return;
    const token = ++revision, id = page;
    const view = document.querySelector('#view');
    if (!view) return;
    try {
        const content = await renderers[id]();
        if (revision !== token || (quiet && (dialog.open || view.contains(document.activeElement) ||
            view.querySelector('.chart rect:hover')))) return;
        const scroll = view.scrollTop;
        view.replaceChildren(...content);
        view.scrollTop = scroll;
    } catch (error) {
        if (revision === token && !quiet) view.replaceChildren(el('p', error.message, 'error'), button('Spróbuj ponownie', () => refresh()));
    }
}
const tableState = new Map();
function table(columns, rows, key = page, filters = []) {
    const state = tableState.get(key) || {query:'', sorting:0, reverse:false, size:50, offset:0, filters:{}};
    tableState.set(key, state);
    const panel = el('div', undefined, 'panel'), tools = el('div', undefined, 'panel-head controls');
    const search = input('search', state.query); search.placeholder = 'Szukaj w tabeli'; search.setAttribute('aria-label','Szukaj w tabeli');
    search.oninput = () => { state.query = search.value; state.offset = 0; draw(); };
    tools.append(search);
    for (const index of filters) {
        const values = [...new Set(rows.map(r => String(r[index])))].sort();
        const filter = select([['', columns[index] + ': wszystkie'], ...values.map(v => [v,v])], state.filters[index] ?? '');
        filter.onchange = () => { state.filters[index] = filter.value; state.offset = 0; draw(); };
        tools.append(filter);
    }
    const grid = el('table'), head = el('tr'), body = el('tbody');
    const headers = columns.map((name, i) => button(name || 'Operacje', () => {
        state.reverse = state.sorting === i ? !state.reverse : false;
        state.sorting = i; draw();
    }));
    headers.forEach(b => head.append(append(el('th'), b)));
    grid.append(append(el('thead'), head), body);
    const footer = el('div', undefined, 'panel-head controls'), label = el('span', undefined, 'muted');
    const size = select([25,50,100,200].map(n => [n,n]), state.size);
    size.setAttribute('aria-label','Wierszy na stronę');
    size.onchange = () => { state.size = Number(size.value); state.offset = 0; draw(); };
    const previous = el('button', 'Poprzednia'), next = el('button', 'Następna');
    previous.onclick = () => { state.offset--; draw(); };
    next.onclick = () => { state.offset++; draw(); };
    footer.append(el('span','Wierszy na stronę'), size, label, previous, next);
    function draw() {
        const column = state.sorting;
        const sortValue = value => {
            const match = /^(−?)(\d+):(\d{2}):(\d{2})$/.exec(value);
            return match ? (match[1] ? -1 : 1) * (Number(match[2])*3600 + Number(match[3])*60 + Number(match[4])) : value;
        };
        const matching = rows.filter(r => r.filter(x => !(x instanceof Node)).join(' ').toLocaleLowerCase().includes(state.query.toLocaleLowerCase()) &&
            Object.entries(state.filters).every(([i,v]) => !v || String(r[i]) === v));
        matching.sort((a,b) => {
            const x = sortValue(a[column]), y = sortValue(b[column]);
            const order = typeof x === 'number' && typeof y === 'number' ? x-y : String(x).localeCompare(String(y),'pl',{numeric:true});
            return state.reverse ? -order : order;
        });
        headers.forEach((b,i) => {
            b.textContent = (columns[i] || 'Operacje') + (i === column ? state.reverse ? ' ↓' : ' ↑' : '');
            b.parentElement.setAttribute('aria-sort', i === column ? state.reverse ? 'descending' : 'ascending' : 'none');
        });
        const count = Math.max(1, Math.ceil(matching.length/state.size));
        state.offset = Math.max(0, Math.min(state.offset, count-1));
        body.replaceChildren(...matching.slice(state.offset*state.size,(state.offset+1)*state.size)
            .map(row => append(el('tr'), ...row.map(value => append(el('td'),value instanceof Node ? value : document.createTextNode(value ?? '—'))))));
        if (!matching.length) {
            const td = el('td','Brak wyników','empty'); td.colSpan = columns.length; body.append(append(el('tr'),td));
        }
        label.textContent = 'Strona ' + (state.offset+1) + ' z ' + count + ' · ' + matching.length + ' wyników';
        previous.disabled = !state.offset; next.disabled = state.offset+1 >= count;
    }
    draw();
    return append(panel, tools, append(el('div',undefined,'table-scroll'),grid), footer);
}
function controls(...nodes) { return append(el('div',undefined,'controls'), ...nodes); }
function actions(...nodes) { return append(el('div',undefined,'actions'), ...nodes); }
function periodFields(withDay = false) {
    const year = input('number', period.year), month = input('number',period.month), day = input('number',period.day);
    year.min = 1900; year.max = 9998; month.min = day.min = 1; month.max = 12;
    day.max = new Date(period.year,period.month,0).getDate();
    for (const [key,node] of [['year',year],['month',month],['day',day]]) {
        node.onchange = () => {
            if (!node.value || !node.checkValidity()) { node.value = period[key]; return; }
            period[key] = Number(node.value);
            period.day = Math.min(period.day, new Date(period.year,period.month,0).getDate());
            refresh();
        };
    }
    return controls(field('Rok',year), field('Miesiąc',month), ...(withDay ? [field('Dzień',day)] : []));
}
async function mutate(name, ...args) {
    const result = await call(name,...args); await refresh(); return result;
}
function confirmed(label, prompt, name, ...args) {
    return button(label, () => edit(prompt, [], () => call(name, ...args)));
}
const strings = obj => Object.entries(obj);
const options = rows => rows.map(x => [x.id,x.name]);
const people = rows => rows.filter(r => r.user.is_active).map(r => [r.employee.id,r.employee.first_name+' '+r.employee.last_name]);
const filter = { employee:'', position:'', department:'', chart:'hours', tasks:'' };
function filterControl(name, items, key) {
    const node = select(items,filter[key]);
    node.setAttribute('aria-label',name);
    node.onchange = () => { filter[key] = node.value; refresh(); };
    return node;
}
function chart(groups, series, title, hours) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns,'svg');
    const tooltip = el('div', undefined, 'chart-tooltip');
    tooltip.hidden = true;
    function showTooltip(bar, x, y) {
        tooltip.textContent = bar.getAttribute('aria-label');
        tooltip.hidden = false;
        const {offsetWidth: width, offsetHeight: height} = tooltip;
        const left = x + width + 20 <= document.documentElement.clientWidth ? x + 12 : x - width - 12;
        const top = y + height + 20 <= document.documentElement.clientHeight ? y + 12 : y - height - 12;
        tooltip.style.left = Math.max(8, left) + 'px';
        tooltip.style.top = Math.max(8, top) + 'px';
    }
    svg.addEventListener('pointermove', ({target, clientX, clientY}) => {
        if (target.matches('rect[aria-label]')) showTooltip(target, clientX, clientY);
        else tooltip.hidden = true;
    });
    svg.addEventListener('pointerleave', () => { tooltip.hidden = true; });
    svg.addEventListener('focusin', ({target}) => {
        const bar = target.getBoundingClientRect();
        showTooltip(target, bar.x + bar.width / 2, bar.y + bar.height / 2);
    });
    svg.addEventListener('focusout', () => { tooltip.hidden = true; });
    svg.setAttribute('viewBox','0 0 960 240');
    svg.setAttribute('role','group'); svg.setAttribute('aria-label',title);
    function shape(tag, attrs, value) {
        const node = document.createElementNS(ns,tag);
        Object.entries(attrs).forEach(([k,v]) => node.setAttribute(k,v));
        if (value !== undefined) node.textContent=value;
        return node;
    }
    const all = series.flatMap(s=>s.values), lo = Math.min(0,...all), hi = Math.max(1,...all);
    const y = n => 190 - (n-lo)/(hi-lo)*165;
    for(let i=0;i<5;i++){
        const n = lo+(hi-lo)*i/4;
        svg.append(shape('line',{x1:55,x2:950,y1:y(n),y2:y(n)}),
            shape('text',{x:47,y:y(n)+4,'text-anchor':'end'},Number(n.toFixed(1))));
    }
    const step = 895/Math.max(1,groups.length), width = Math.min(48,step*.68/series.length);
    const measure = document.createElement('canvas').getContext('2d');
    const font = getComputedStyle(document.documentElement).fontFamily;
    groups.forEach((g,i)=>{
        const x=55+step*(i+.5);
        if (groups.length<=31 || i%Math.ceil(groups.length/24)===0) {
            const full = String(g);
            let short = full;
            measure.font = '12px ' + font;
            const available = step * (groups.length <= 31 ? 1 : Math.ceil(groups.length/24)) - 8;
            while (short && measure.measureText(short === full ? short : short + '…').width > available) {
                short = short.slice(0, -1);
            }
            if (short) {
                const label = shape('text',{x,y:212,'text-anchor':'middle'},short === full ? full : short + '…');
                if (short !== full) label.append(shape('title',{},full));
                svg.append(label);
            }
        }
        series.forEach((s,j)=>{
            const value=s.values[i];
            if (!value) return;
            const label=String(g)+' — '+s.name+': '+ (hours ? duration(value*3600) : value);
            const left=x+(j-series.length/2)*width;
            const rect=shape('rect',{x:left,y:Math.min(y(value),y(0)),width:Math.max(1,width-2),height:Math.abs(y(value)-y(0)),
                rx:2,class:j?'secondary':'',tabindex:0,'aria-label':label});
            svg.append(rect);
            const short=Number(value.toFixed(1)).toString();
            measure.font = '700 13px ' + font;
            const barWidth = Math.max(1,width-2);
            if (barWidth >= measure.measureText(short).width + 6 && Math.abs(y(value)-y(0)) >= 19)
                svg.append(shape('text',{x:left+barWidth/2,y:(y(value)+y(0))/2,'dominant-baseline':'central','text-anchor':'middle',class:'bar-value','pointer-events':'none'},short));
        });
    });
    const heading=append(el('div',undefined,'panel-head'),el('h2',title),el('span',series.map(s=>s.name).join(' / '),'muted'));
    return append(el('section',undefined,'panel'),heading,append(el('div',undefined,'chart'),svg,tooltip));
}
function reportChart(r) {
    const kind = filter.chart;
    if (kind === 'hours') return chart(r.days.map(d=>d.day),[
        {name:'Plan',values:r.days.map(d=>d.planned/3600)}, {name:'Praca',values:r.days.map(d=>d.actual/3600)}
    ],'Godziny w kolejnych dniach',true);
    if (['tasks','actual','balance'].includes(kind)) {
        const isTime=kind!=='tasks', title={tasks:'Wykonane zadania',actual:'Godziny pracowników',balance:'Bilans godzin'}[kind];
        return chart(r.employees.map(x=>x.name),[{name:title,values:r.employees.map(x=>x[kind==='tasks'?'completed':kind]/(isTime?3600:1))}],title,isTime);
    }
    const counts=new Map();
    for(const row of r.employees.filter(e=>e.active)) counts.set(row[kind],(counts.get(row[kind])||0)+1);
    const title={position:'Osoby na stanowiskach',department:'Osoby w działach',age:'Wiek pracowników'}[kind];
    return chart([...counts.keys()],[{name:'Osoby',values:[...counts.values()]}],title,false);
}
const renderers = {
    async report() {
        const tools=periodFields();
        tools.classList.add('report-controls');
        if (admin()) {
            const all=await call('employees');
            tools.append(field('Pracownik', filterControl('Pracownik',[['','Wszyscy pracownicy'],...all.map(r=>[r.employee.id,r.employee.first_name+' '+r.employee.last_name])],'employee')));
            for(const [key,name] of [['position','Stanowisko'],['department','Dział']])
                tools.append(field(name, filterControl(name,[['','Wszystkie'],...[...new Set(all.map(r=>r[key]))].map(x=>[x,x])],key)));
        }
        const types=[['hours','Godziny dziennie'],['tasks','Wykonane zadania']];
        if(admin()) types.push(['actual','Godziny pracowników'],['balance','Bilans godzin'],['position','Osoby na stanowiskach'],['department','Osoby w działach'],['age','Wiek pracowników']);
        tools.append(field('Wykres', filterControl('Wykres',types,'chart')));
        const r=await call('report',period.year,period.month,filter.employee ? Number(filter.employee) : null,filter.position||null,filter.department||null);
        const metrics=el('div',undefined,'metrics');
        for(const [name,value,hint] of [
            ['Aktywne osoby',r.active_count,'Konta pracowników'],['Zakończone zadania',r.completed_count,'W wybranym miesiącu'],
            ['Przepracowano',duration(r.actual),'Rzeczywisty czas pracy'],['Bilans miesiąca',duration(r.balance),'Względem całego planu']
        ]) metrics.append(append(el('div',undefined,'metric'),el('span',name),el('strong',value),el('small',hint)));
        const summary=el('p','Bilans do teraz: '+duration(r.elapsed_balance)+(r.next_shift&&!admin()?' · Następna zmiana: '+formatDate(r.next_shift.starts_at):''),'muted');
        return [tools, metrics, summary, reportChart(r), table(['Pracownik','Stanowisko','Dział','Wiek','Plan','Praca','Bilans','Zadania','Czas zadań'],
            r.employees.map(x=>[x.name,x.position,x.department,x.age,duration(x.planned),duration(x.actual),duration(x.balance),x.completed,duration(x.task_seconds)]),'report',[1,2])];
    },
    async employees() {
        const [rows, positions, departments] = await Promise.all([call('employees'),call('catalog','positions'),call('catalog','departments')]);
        function form(row) {
            const e=row?.employee||{}, u=row?.user||{};
            const fields=[['first_name','Imię','text',e.first_name],['last_name','Nazwisko','text',e.last_name],['birth_date','Urodzenie','date',e.birth_date],
                ['hire_date','Zatrudnienie','date',e.hire_date],['email','E-mail','email',e.email],['phone','Telefon','tel',e.phone],['login','Login','text',u.login],
                ['position_id','Stanowisko','number',e.position_id,options(positions)],['department_id','Dział','number',e.department_id,options(departments)],
                ['is_active','Aktywne konto','checkbox',u.is_active??true]];
            if(!row)fields.push(['password','Hasło początkowe','password']);
            edit(row?'Edytuj pracownika':'Dodaj pracownika',fields,v=>call('save_employee',v,e.id||null));
        }
        return [controls(button('Dodaj pracownika',()=>form(),true)), table(['ID','Pracownik','Login','Stanowisko','Dział','Aktywne',''],
            rows.map(r=>[r.employee.id,r.employee.first_name+' '+r.employee.last_name,r.user.login,r.position,r.department,r.user.is_active?'Tak':'Nie',
                actions(button('Edytuj',()=>form(r)),button('Reset hasła',()=>edit('Reset hasła',[['password','Nowe hasło','password']],v=>call('reset_password',r.employee.id,v.password))),
                    ...(r.user.is_active?[confirmed('Dezaktywuj','Dezaktywować konto?','deactivate_employee',r.employee.id)]:[]))]),'employees',[3,4,5])];
    },
    async schedule() {
        const tools=periodFields(), rows = await call('schedule',period.year,period.month);
        const r=await call('report',period.year,period.month);
        let rowActions=()=>[];
        if(admin()){
            const [emp,pos]=await Promise.all([call('employees'),call('catalog','positions')]);
            const form=(e={})=>edit('Zmiana w grafiku',[
                ['employee','Pracownik','number',e.employee_id,people(emp)],['start','Początek','datetime-local',e.starts_at?.slice(0,16)||localDate()],
                ['end','Koniec','datetime-local',e.ends_at?.slice(0,16)||localDate(new Date(Date.now()+28800000))]
            ],v=>call('save_schedule',v.employee,v.start,v.end,e.id||null));
            tools.append(button('Dodaj zmianę',()=>form(),true),button('Grafik stanowiska',()=>edit('Utwórz grafik stanowiska',[
                ['position','Stanowisko','number',null,options(pos)],['start','Początek','time','08:00'],['end','Koniec','time','16:00'],
                ...['Poniedziałek','Wtorek','Środa','Czwartek','Piątek','Sobota','Niedziela'].map((d,i)=>['day'+i,d,'checkbox',i<5]),
                ['replace','Zastąp wpisy miesiąca','checkbox',false],
            ],async v=>{
                const days=Array.from({length:7},(_,i)=>i).filter(i=>v['day'+i]);
                const [created,skipped]=await call('bulk_schedule',v.position,period.year,period.month,days,v.start,v.end,v.replace);
                tell('Utworzono: '+created+' · pominięto: '+skipped);
            })),button('Usuń grafik stanowiska',()=>edit('Usuń grafik stanowiska w wybranym miesiącu',[['position','Stanowisko','number',null,options(pos)]],v=>call('delete_month_schedule',v.position,period.year,period.month))));
            rowActions=e=>[actions(button('Edytuj',()=>form(e)),confirmed('Usuń','Usunąć zmianę?','delete_schedule',e.id))];
        }
        return [tools,el('p','Plan: '+duration(r.planned)+' · Praca: '+duration(r.actual)+' · Bilans: '+duration(r.balance)+(r.next_shift&&!admin()?' · Następna zmiana: '+formatDate(r.next_shift.starts_at):''),'muted'),
            table(['ID','Pracownik','Początek','Koniec',...(admin()?['']:[])],rows.map(({entry:e,employee})=>[e.id,employee,formatDate(e.starts_at),formatDate(e.ends_at),...rowActions(e)]),'schedule',[1])];
    },
    async work() {
        const tools=periodFields(true), rows=await call('work',period.year,period.month);
        const active=admin()?null:await call('active_work');
        if(!admin()) tools.append(active ? confirmed('STOP','Zakończyć pracę?','finish_work') : button('START',()=>mutate('start_work'),true));
        const start = new Date(period.year,period.month-1,period.day), end = new Date(period.year,period.month-1,period.day+1);
        const sum=el('p',undefined,'muted');
        function update() {
            const total=rows.reduce((n,{entry:e})=>n+Math.max(0,Math.min(+end,e.finished_at?Date.parse(e.finished_at):Date.now())-Math.max(+start,Date.parse(e.started_at)))/1000,0);
            sum.textContent='Czas w dniu '+localDate(start).slice(0,10)+': '+duration(total)+' · tabela pokazuje cały miesiąc';
        }
        update(); sum.updateClock=update;
        const clock=el('p',active?duration(elapsed(active.started_at)):'Brak aktywnej sesji',active?'clock':'muted');
        if(active)clock.dataset.started=active.started_at;
        return [tools,...(admin()?[]:[clock]),sum,table(['ID','Pracownik','Rozpoczęcie','Zakończenie','Czas sesji','Korekta',...(admin()?['']:[])],
            rows.map(({entry:e,employee})=>{
                const sessionTime=e.finished_at?duration((Date.parse(e.finished_at)-Date.parse(e.started_at))/1000):el('span',duration(elapsed(e.started_at)));
                if(!e.finished_at)sessionTime.dataset.started=e.started_at;
                const correct=()=>edit('Korekta czasu pracy',[['start','Początek','datetime-local',e.started_at.slice(0,16)],
                    ['end','Koniec','datetime-local',e.finished_at?.slice(0,16)||localDate()],['note','Powód','text']],v=>call('correct_work',e.id,v.start,v.end,v.note));
                return [e.id,employee,formatDate(e.started_at),formatDate(e.finished_at),sessionTime,e.correction_note||'—',...(admin()?[actions(button('Korekta',correct))]:[])];
            }),'work',[1])];
    },
    async tasks() {
        const rows=await call('tasks');
        const positions=admin()?await call('catalog','positions'):[];
        const tabs=admin()?[['','Wszystkie'],...strings(statusNames)]:strings(statusNames).filter(([id])=>id!=='CANCELLED');
        const tools=controls(filterControl('Status',tabs,'tasks'));
        const details=t=>{
            dialog.replaceChildren(el('h2',t.title),el('p',t.description||'Brak opisu'),el('p','Termin: '+formatDate(t.deadline),'muted'),button('Zamknij',()=>dialog.close()));
            dialog.oncancel=null;
            dialog.showModal();
        };
        function form(t={}) {
            edit(t.id?'Edytuj zadanie':'Dodaj zadanie',[
                ['title','Nazwa','text',t.title],['description','Opis','textarea',t.description],['position_id','Stanowisko','number',t.position_id,options(positions)],
                ['estimated_minutes','Szacunek w minutach','number',t.estimated_minutes||30],['deadline','Termin','datetime-local',t.deadline?.slice(0,16)||localDate()],
                ['priority','Priorytet','text',t.priority||'MEDIUM',strings(priorityNames)]
            ],v=>call('save_task',v,t.id||null));
        }
        if(admin())tools.append(button('Dodaj zadanie',()=>form(),true));
        const employeeId = admin() ? null : await call('employee_id');
        return [tools,table(['ID','Zadanie','Stanowisko','Priorytet','Status','Wykonuje','Termin','Plan (min)','Czas',''],
            rows.filter(({task:t})=>!filter.tasks||t.status===filter.tasks).map(({task:t,position,employee,seconds})=>{
                let counter=duration(seconds);
                if(t.status==='IN_PROGRESS'){
                    counter=el('span',counter);
                    counter.dataset.started=new Date(Date.now()-seconds*1000).toISOString();
                }
                const ops=[button('Podgląd',()=>details(t))];
                if(admin()&&['TODO','IN_PROGRESS'].includes(t.status))ops.push(button('Edytuj',()=>form(t)),confirmed('Anuluj','Anulować zadanie?','cancel_task',t.id));
                if(!admin()&&t.status==='TODO')ops.push(button('Rozpocznij',()=>mutate('start_task',t.id),true));
                if(!admin()&&t.status==='IN_PROGRESS'&&t.assigned_employee_id===employeeId)
                    ops.push(confirmed('Zakończ','Potwierdzić wykonanie zadania?','finish_task',t.id));
                return [t.id,t.title,position,priorityNames[t.priority],statusNames[t.status],employee,formatDate(t.deadline),t.estimated_minutes,counter,actions(...ops)];
            }),'tasks',[2,3,4,5])];
    },
    async absences() {
        const rows=await call('absences'), staff=admin()?people(await call('employees')):[];
        function form(a={}) {
            edit('Nieobecność',[
                ['employee_id','Pracownik','number',a.employee_id,staff],['type','Rodzaj','text',a.type||'VACATION',strings(absenceNames)],
                ['date_from','Od','date',a.date_from||localDate().slice(0,10)],['date_to','Do','date',a.date_to||localDate().slice(0,10)],['note','Notatka','textarea',a.note],
            ],v=>call('save_absence',v,a.id||null));
        }
        return [...(admin()?[controls(button('Dodaj nieobecność',()=>form(),true))]:[]),table(['ID','Pracownik','Rodzaj','Od','Do','Notatka',...(admin()?['']:[])],
            rows.map(({absence:a,employee})=>[a.id,employee,absenceNames[a.type],a.date_from,a.date_to,a.note,
                ...(admin()?[actions(button('Edytuj',()=>form(a)),confirmed('Usuń','Usunąć nieobecność?','delete_absence',a.id))]:[])]),'absences',[1,2])];
    },
    async audit() {
        const logs=await call('audit');
        return [table(['ID','Data','ID konta','Operacja','Szczegóły'],logs.map(r=>[r.id,formatDate(r.created_at),r.user_id,r.action,r.details]),'audit',[3])];
    },
    async profile() {
        const values=await call('profile'), list=el('dl',undefined,'profile panel');
        Object.entries(values).forEach(([name,value])=>list.append(el('dt',name),el('dd',value)));
        return [list,controls(button('Zmień hasło',()=>changePassword(),true))];
    },
};
for(const kind of ['positions','departments']) renderers[kind]=async()=>{
    const rows=await call('catalog',kind,true);
    const form=(e={})=>edit(e.id?'Edytuj lub przywróć wpis':'Dodaj wpis',[['name','Nazwa','text',e.name]],v=>call('save_catalog',kind,v.name,e.id||null));
    return [controls(button('Dodaj',()=>form(),true)),table(['ID','Nazwa','Aktywne',''],rows.map(r=>[r.id,r.name,r.is_active?'Tak':'Nie',
        actions(button('Edytuj / przywróć',()=>form(r)),...(r.is_active?[confirmed('Archiwizuj','Zarchiwizować wpis?','delete_catalog',kind,r.id)]:[]))]),kind,[2])];
};
async function init() {
    try { actor = await call('session'); showSession(); }
    catch (error) { showLogin(); tell(error.message); }
}
if(window.pywebview?.api) init();
else window.addEventListener('pywebviewready',init,{once:true});
setInterval(()=>{
    document.querySelectorAll('[data-started]').forEach(node=>{node.textContent=duration(elapsed(node.dataset.started));});
    document.querySelectorAll('#view > p').forEach(node=>node.updateClock?.());
},1000);
setInterval(async()=>{
    const view=document.querySelector('#view');
    if(pending||!view||dialog.open||view.contains(document.activeElement)||view.matches(':hover'))return;
    pending=true;
    try{await refresh(true);}finally{pending=false;}
},5000);
