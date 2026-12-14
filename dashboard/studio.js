/* Offline Studio. The Python engine provides all evidence and frozen weights.
   The browser only computes descriptive summaries and the user's own basket. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const model = JSON.parse($("data").textContent);
  const host = $("studio");
  const state = {
    lang: "it", page: "overview", scenario: Math.max(0, model.scenarios.findIndex(s => s.fee === (model.defaultFee ?? 100))),
    benchmark: "static", measure: "equity", query: "", sort: "total", reverse: true,
    family: "all", selected: new Map(), regime: "", activePoint: null,
  };
  const t = (it, en) => state.lang === "it" ? it : en;
  const number = (v, precision = 2) => v.toLocaleString(t("it-IT", "en-US"), {
    minimumFractionDigits: precision, maximumFractionDigits: precision,
  });
  const signed = (v, n = 2) => (v > 0 ? "+" : v < 0 ? "−" : "") + number(Math.abs(v), n);
  const pct = (v, n = 2) => Number.isFinite(v) ? signed(v * 100, n) + "%" : "—";
  const pp = v => signed(v * 100) + " pp";
  const tone = v => v < 0 ? "negative" : v > 0 ? "positive" : "muted";
  const date = (d, year = true) => new Date(d + "T12:00:00Z").toLocaleDateString(t("it-IT","en-GB"), {
    day: "numeric", month: "short", year: year ? "numeric" : undefined, timeZone: "UTC",
  });
  const esc = x => String(x).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#39;");
  const last = x => x[x.length - 1];
  const sum = xs => xs.reduce((a,b) => a + b, 0);
  const scenario = () => model.scenarios[state.scenario];
  const days = model.days;
  const colors = {
    lime: "#c0f578", blue: "#a6aeff", rose: "#fe9386", soft: "#8995a8", teal: "#6ad8bb",
    TREND_UP_LOW_VOL: "#74ddb6", TREND_UP_HIGH_VOL: "#abafff", RANGE_NORMAL: "#80b9eb",
    TREND_DOWN_OR_CHOP: "#f7bd78", DRAWDOWN_STRESS: "#f08880",
  };
  const names = () => ({
    dynamic: t("Dinamico", "Dynamic"), static: t("Pesi uguali", "Equal weights"),
    top: `Top ${model.topK} ${t("fisso","fixed")}`, blend: t("Mix fisso", "Fixed blend"),
    budget: t("Stessa quota", "Same budget"), custom: t("Il mio paniere", "My basket"),
    MOM: "Momentum", REV: t("Ritorno alla media", "Mean reversion"), VOL: t("Bassa volatilità", "Low volatility"),
    TREND_UP_LOW_VOL: t("Rialzo stabile","Steady uptrend"),
    TREND_UP_HIGH_VOL: t("Rialzo volatile","Volatile uptrend"),
    TREND_DOWN_OR_CHOP: t("Ribasso o instabilità","Decline or chop"),
    RANGE_NORMAL: t("Laterale","Range-bound"),
    DRAWDOWN_STRESS: t("Stress","Stress"),
  });
  const name = key => names()[key] ?? key;
  const labels = () => ({
    overview: t("Panoramica","Overview"), strategies: t("Strategie","Strategies"),
    regimes: t("Regimi","Regimes"), method: t("Metodo","Method"),
  });
  const glyphs = {
    overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    strategies: "M4 20V10m8 10V4m8 16v-7",
    regimes: "M2 12h5l3-9 4 18 3-9h5",
    method: "M5 3h11l3 3v15H5z M9 9h6m-6 4h6m-6 4h4",
    down: "m6 9 6 6 6-6", right: "M4 12h16m-6-6 6 6-6 6",
    export: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
    chart: "M3 4v16h18M6 14l5-6 4 4 6-8",
    calendar: "M4 5h16v16H4z M4 10h16 M8 3v4m8-4v4",
    layers: "m3 7 9-5 9 5-9 5z M3 12l9 5 9-5 M3 17l9 5 9-5",
    clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l3 2",
    plus: "M12 5v14M5 12h14", cross: "M6 6l12 12M6 18 18 6", check: "m4 12 5 5L20 6",
    language: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M3 12h18 M12 3a14 14 0 0 0 0 18 14 14 0 0 0 0-18",
    lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 15v2",
    search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6",
    code: "m8 6-6 6 6 6m8-12 6 6-6 6m-2-15-4 18",
    print: "M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6z",
    arrow: "M6 18 18 6H7m11 0v11",
    reset: "M3 4v6h6 M4 9a9 9 0 1 1 1 9",
    fall: "M3 5v15h18M6 8l5 4 4-2 6 7",
    target: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  };
  const icon = (id, size=16) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${glyphs[id]}"/></svg>`;
  const mark = `<svg width="36" height="36" aria-hidden="true" viewBox="0 0 40 40" fill="currentColor">
    <path d="M1 34 17 5h7L8 34zM13 34l13-23 4 7-9 16zM26 34l6-11 6 11z"/></svg>`;
  const tag = (text, cls="") => `<span class="badge ${cls}">${text}</span>`;
  const link = (page,text) => `<button type="button" class="link" data-page="${page}">${text} ${icon("right")}</button>`;
  const switcher = (key, choices, label) => `<div class="segments" role="group" aria-label="${esc(label)}">${
    choices.map(([value,txt]) => `<button data-${key}="${value}" aria-pressed="${state[key] === value}">${txt}</button>`).join("")
  }</div>`;
  const select = (id, options, value, label) => `<label class="widget">
    <select id="${id}" aria-label="${esc(label)}">${options.map(([k,v]) => `<option value="${k}" ${k===value?"selected":""}>${esc(v)}</option>`).join("")}</select>${icon("down",14)}</label>`;
  const codes = [...new Set(model.regimes)];
  const regimesByCount = codes.map(key => ({ key, count: model.regimes.filter(r => r === key).length })).sort((a,b) => b.count-a.count);
  state.regime = regimesByCount[0].key;

  function header() {
    const exportItems = [
      ["paths","chart",t("Curve giornaliere","Daily paths") + " · CSV"],
      ["catalog","strategies",t("Strategie","Strategies") + " · CSV"],
      ["report","code",t("Esperimento","Experiment") + " · JSON"],
      ["print","print",t("Stampa vista","Print view")],
    ];
    return `<header class="topbar"><div class="wrap header">
      <button class="brand" data-page="overview" aria-label="Adaptive Equity">${mark}<div>Adaptive Equity<div class="over">Portfolio Studio</div></div></button>
      <nav class="nav" aria-label="${t("Sezioni","Sections")}">
        ${Object.entries(labels()).map(([k,v]) => `<button data-page="${k}" ${k === state.page?'aria-current="page"':""}>${icon(k,17)}${v}</button>`).join("")}
      </nav>
      <div class="tools flex">
        <button class="btn ghost" data-action="language" aria-label="${t("Switch to English","Passa all’italiano")}">${icon("language")} ${state.lang.toUpperCase()}</button>
        <button class="btn accent" id="export" data-action="export" aria-controls="exportmenu" aria-expanded="false" aria-label="${t("Esporta","Export")}">${icon("export")}<span>${t("Esporta","Export")}</span>${icon("down",14)}</button>
        <div class="dropdown" id="exportmenu" hidden>${exportItems.map(([id,g,txt]) => `<button data-export="${id}">${icon(g)}${txt}</button>`).join("")}</div>
      </div>
    </div></header>`;
  }

  function intro() {
    const title = {
      overview: t("Analisi del portafoglio","Portfolio analysis"),
      strategies: t("Laboratorio strategie","Strategy lab"),
      regimes: t("Regimi di mercato","Market regimes"),
      method: t("Metodo e verifiche","Method and evidence"),
    }[state.page];
    const fees = model.scenarios.map((v,i) => [i, number(v.fee/100, v.fee%100 ? 2 : 0)+"%"]);
    const costName = t("Costo per operazione completa","Round-trip cost");
    return `<div class="intro split">
      <div><div class="row title-row"><h1>${title}</h1>${tag(t("Fuori campione","Out of sample"),"green")}</div>
        <div class="meta"><span>${icon("calendar",15)}${date(days[0])} – ${date(last(days))}</span><span>${icon("clock",15)}${days.length} ${t("sedute","sessions")}</span>
        <span>${icon("layers",15)}${scenario().catalog.length} ${t("strategie","strategies")}</span></div>
      </div>
      <div class="costs row"><span class="switch-label">${costName}</span>${switcher("scenario",fees,costName)}</div>
    </div>`;
  }

  function compound(values) {
    let wealth = 1;
    return values.map(v => (wealth *= 1 + v) - 1);
  }
  function drawdown(values) {
    let peak = 1;
    return values.map(v => {peak = Math.max(peak, v + 1); return (v + 1)/peak - 1;});
  }
  const returns = curve => curve.map((v,i) => (1+v)/(1+(curve[i-1]??0))-1);
  function spark(values, color, w=100, h=34) {
    const lo = Math.min(...values), spread = Math.max(...values) - lo || 1;
    const points = values.map((v,i) => `${(i*w/Math.max(values.length-1,1)).toFixed(1)},${(h-2-(v-lo)/spread*(h-4)).toFixed(1)}`).join(" ");
    return `<svg class="spark" aria-hidden="true" viewBox="0 0 ${w} ${h}"><polyline points="${points}" stroke="${color}" fill="none" stroke-width="1.5" stroke-linejoin="round"/></svg>`;
  }
  function metric(label, value, hint, curve, color, cls="", glyph="") {
    return `<article class="metric ${cls}"><div class="label">${glyph ? icon(glyph,15) : ""}${label}</div><div class="value" style="color:${color}">${value}</div>
    ${curve ? spark(curve,color) : ""}<small>${hint}</small></article>`;
  }

  function kpis() {
    const s = scenario(), b = state.benchmark, d = s.paths.dynamic;
    const delta = last(d) - last(s.paths[b]);
    const perm = s.trial.permutation;
    return `<div class="cards">
    ${metric(t("Portafoglio dinamico","Dynamic portfolio"),pct(last(d)),t("Risultato netto simulato","Simulated net return"), d,colors.lime,"lead","chart")}
    ${metric(name(b),pct(last(s.paths[b])),t("Scarto del dinamico","Dynamic minus benchmark")+" · "+pp(delta),s.paths[b],colors.blue,"","layers")}
    ${metric(t("Perdita massima","Max drawdown"),pct(s.drawdowns.dynamic),t("Dal massimo precedente","From previous peak"),drawdown(d),colors.rose,"","fall")}
    ${metric(t("Test di rotazione","Shift test"),"p = "+number(perm.p_value,3),perm.n+" "+t("rotazioni","shifts")+" · "+t("soglia","threshold")+" "+number(s.trial.config.alpha,2),null,"var(--ink)","","target")}
    </div>`;
  }

  function graphPanel(custom=false) {
    const title = custom ? t("Paniere e strategia dinamica","Basket and dynamic strategy") : t("Andamento del portafoglio","Portfolio performance");
    const toggle = switcher("measure", [["equity",t("Rendimento","Return")],["loss",t("Perdite","Drawdown")]], t("Misura","Metric"));
    const comparator = select("compare",["static","top","blend","budget"].map(key=>[key,name(key)]),state.benchmark,t("Confronto","Benchmark"));
    return `<article class="panel chart">
      <div class="split head"><h2>${title}</h2>${custom ? "" : comparator}</div>
      <div class="legend" id="legend"></div>
      <div class="plot" id="plot" tabIndex="0" role="group" aria-label="${t("Grafico interattivo. Usa le frecce per esplorare le sedute.","Interactive chart. Use the arrow keys to explore sessions.")}"></div>
      <div class="chart-foot split"><span class="flex">${icon("regimes",15)}${link("regimes",t("Regimi di mercato","Market regimes"))}</span>${toggle}</div>
    </article>`;
  }

  let observer = null;
  function paintPlot() {
    const plot = $("plot");
    if (!plot) return;
    if (observer) observer.disconnect();
    const s = scenario();
    const isCustom = state.page === "strategies";
    const primary = isCustom ? "custom" : "dynamic", secondary = isCustom ? "dynamic" : state.benchmark;
    const first = isCustom ? basket().curve : s.paths.dynamic;
    const second = s.paths[secondary];
    const loss = state.measure === "loss";
    const a = loss ? drawdown(first) : first;
    const b = loss ? drawdown(second) : second;
    const point = series => loss ? Math.min(...series) : last(series);
    const dot = color => `<i class="swatch" style="color:${color}"></i>`;
    $("legend").innerHTML = `<span>${dot(colors.lime)}${name(primary)} <b class="bright">${pct(point(a))}</b></span>
       <span>${dot(colors.blue)}${name(secondary)} <b class="lilac">${pct(point(b))}</b></span>
       ${loss?`<span>${t("Minimi","Troughs")}</span>`:""}`;
    let active = null;
    const draw = () => {
      const w = plot.clientWidth, h = plot.clientHeight;
      if (w < 100 || h < 80) return;
      const left = w<480?44:55, right = 12, top = 14, bottom = h-53;
      const width = w-left-right, n = days.length;
      const min = Math.min(0,...a,...b), max = Math.max(0,...a,...b);
      const rawStep = Math.max((max-min)/5,0.0001);
      const scale = 10 ** Math.floor(Math.log10(rawStep));
      const step = ([1,2,2.5,4,5,10].find(v=>v*scale >= rawStep) || 10) * scale;
      const lo = Math.floor(min/step)*step, hi = Math.ceil(max/step)*step || (lo === 0 ? step : 0);
      const x = i => left+(i+1)*width/n;
      const y = v => top + (bottom-top)*(hi-v)/(hi-lo);
      const linePath = vals => "M"+left+" "+y(0)+" "+vals.map((v,i)=>"L"+x(i).toFixed(2)+" "+y(v).toFixed(2)).join("");
      const pathA = linePath(a), pathB = linePath(b);
      const grid = [];
      for(let j=0;j<=Math.round((hi-lo)/step);j++) {
        const val = lo+j*step, axis = Math.abs(val)<1e-10;
        grid.push(`<path d="M${left} ${y(val)}h${width}" stroke="${axis?"#56606e":"#2a3039"}" ${axis?'stroke-dasharray="4 4"':""}/>
          <text x="${left-9}" y="${y(val)+4}" text-anchor="end">${number(axis?0:val*100,step<.01?2:step<.05?1:0)}%</text>`);
      }
      const blocks = [];
      let start=0;
      for(let i=1;i<=n;i++) {
        if(i===n || model.regimes[i]!==model.regimes[start]) {
          blocks.push(`<rect x="${x(start-1)}" y="${bottom+11}" width="${(i-start)*width/n+.15}" height="6" fill="${colors[model.regimes[start]]||colors.soft}" opacity=".87"/>`);
          start=i;
        }
      }
      const months = days.map((d,i)=>i===0||d.slice(0,7)!==days[i-1].slice(0,7)?i:null).filter(i=>i!==null);
      const stride = Math.max(1, Math.ceil(months.length / Math.max(2,Math.floor(width/57))));
      const ticks = months.filter((_,i)=>!(i%stride)).map(i=>{
        const dt = new Date(days[i]+"T12:00:00Z");
        const label = dt.toLocaleString(t("it-IT","en-GB"),{month:"short", timeZone:"UTC", ...(months.length>12?{year:"2-digit"}:{})});
        return `<text x="${x(i)}" y="${h-10}" text-anchor="${i?"middle":"start"}">${label}</text>`;
      }).join("");
      plot.innerHTML = `<svg aria-hidden="true" viewBox="0 0 ${w} ${h}">
        <defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${colors.lime}" stop-opacity=".16"/><stop offset="1" stop-color="${colors.lime}" stop-opacity=".012"/></linearGradient></defs>
        ${grid.join("")}${ticks}${blocks.join("")}
        <path d="${pathA}L${w-right} ${bottom}L${left} ${bottom}Z" fill="url(#wash)"/>
        <g fill="none" stroke-linejoin="round" stroke-linecap="round">
        <path d="${pathB}" stroke="${colors.blue}" stroke-width="1.85"/>
        <path d="${pathA}" stroke="${colors.lime}" stroke-width="2.35"/></g>
        <circle cx="${x(n-1)}" cy="${y(last(a))}" r="4" fill="${colors.lime}" stroke="#11161b" stroke-width="1.5"/>
        <circle cx="${x(n-1)}" cy="${y(last(b))}" r="3.5" fill="${colors.blue}" stroke="#11161b" stroke-width="1.5"/>
        <g id="cursor"></g></svg><div id="tip" class="tip" role="status" hidden></div>`;
      const show = pos => {
        const i=Math.max(0,Math.min(n-1,pos));
        active=i;
        const tip=$("tip");
        tip.hidden=false;
        tip.innerHTML=`<b>${date(days[i])}</b><div class="split"><span>${name(primary)}</span><b class="bright">${pct(a[i])}</b></div>
          <div class="split"><span>${name(secondary)}</span><b class="lilac">${pct(b[i])}</b></div>
          <div style="color:${colors[model.regimes[i]]}">${esc(name(model.regimes[i]))}</div>`;
        tip.style.left = Math.max(0,Math.min(w-tip.offsetWidth,x(i)+(x(i)<w/2?13:-13-tip.offsetWidth)))+"px";
        $("cursor").innerHTML=`<path d="M${x(i)} ${top}V${bottom+17}" stroke="#cfd5df99" stroke-dasharray="3,4"/>
        <circle cx="${x(i)}" cy="${y(a[i])}" r="4" fill="${colors.lime}" stroke="#12151a"/>
        <circle cx="${x(i)}" cy="${y(b[i])}" r="4" fill="${colors.blue}" stroke="#12151a"/>`;
      };
      const hide=()=>{active=null;$("tip").hidden=true;$("cursor").replaceChildren();};
      plot.onpointermove = plot.onpointerdown = e=>show(Math.round((e.clientX-plot.getBoundingClientRect().left-left)*n/width)-1);
      plot.onpointerleave = e=>{if(e.pointerType==="mouse")hide();};
      plot.onblur=hide;
      plot.onkeydown = e=>{
        if(e.key==="Escape") return hide();
        if(["ArrowLeft","ArrowRight","Home","End"].includes(e.key)) {
          e.preventDefault();
          show(e.key==="Home"?0:e.key==="End"?n-1:(active??(n-1))+(e.key==="ArrowLeft"?-1:1));
        }
      };
    };
    draw();
    observer = new ResizeObserver(draw);
    observer.observe(plot);
  }

  function gates() {
    const s = scenario(), perm=s.trial.permutation, pass = Object.values(s.trial.gates);
    const n=pass.filter(Boolean).length;
    const comparison=t(
      `In ${perm.exceedances} rotazioni su ${perm.n}, spostare le date dei regimi ha dato un risultato uguale o migliore.`,
      `In ${perm.exceedances} of ${perm.n} shifts, moving regime dates matched or beat the observed return.`
    );
    const items = [
      [t("Supera i pesi uguali","Beats equal weights"),t("A parità di costi","Same cost basis"),pp(last(s.paths.dynamic)-last(s.paths.static))],
      [t("Supera i primi","Beats the top")+" "+model.topK,t("Scelti prima del test","Selected before evaluation"),pp(last(s.paths.dynamic)-last(s.paths.top))],
      [t("Tempismo significativo","Significant timing"),"p ≤ "+number(s.trial.config.alpha),"p "+number(perm.p_value,3)],
    ];
    return `<article class="panel tests">
      <div class="split"><h2>${t("Verifica del modello","Model checks")}</h2><span class="score">${n} / 3</span></div>
      <div><p class="readout ${n===3?'positive':'amber'}">${n===3?t("Tre controlli superati","Three checks passed"):t("Vantaggio non dimostrato","No clear advantage")}</p>
      <p class="body">${n===3?t("Il campione supera le tre soglie. Serve una replica indipendente.","All thresholds cleared in this sample. An independent replication is required."):
        comparison}</p></div>
      <div>${items.map(([title,hint,value],i)=>`<div class="gate">
        <span class="mark ${pass[i]?"ok":""}" aria-label="${pass[i]?t("Superato","Pass"):t("Non superato","Fail")}">${icon(pass[i]?"check":"cross",15)}</span>
        <div>${title}<small>${hint}</small></div>
        <span class="num ${pass[i]?"positive":"negative"}">${value}</span></div>`).join("")}</div>
      ${link("method",t("Come leggere il test","Understanding the test"))}</article>`;
  }

  function monthsPanel() {
    const byMonth = {};
    const daily = returns(scenario().paths.dynamic);
    days.forEach((day,i)=>{
      const key=day.slice(0,7);
      byMonth[key]=(byMonth[key]??1)*(1+daily[i]);
    });
    const good=Object.values(byMonth).filter(v=>v>1).length;
    const cells = Object.entries(byMonth).map(([m,w])=>{
      const v=w-1, rgb = v>=0?"95,219,177":"255,135,125";
      const label=new Date(m+"-01T12:00:00Z").toLocaleString(t("it-IT","en-GB"),{
        month:"short", timeZone:"UTC", ...(Object.keys(byMonth).length>12?{year:"2-digit"}:{})
      });
      return `<div class="month" style="background:rgba(${rgb},${.04+Math.min(.21,Math.abs(v)*1.85)})">
        <small>${label}</small><b class="${tone(v)}">${pct(v,1)}</b></div>`;
    }).join("");
    return `<article class="panel"><div class="split panel-title"><h2>${t("Rendimenti mensili","Monthly returns")}</h2>
      ${tag(good+" / "+Object.keys(byMonth).length+" "+t("positivi","positive"))}</div>
      <small>${t("Portafoglio dinamico, al netto dei costi simulati.","Dynamic portfolio after simulated costs.")}</small>
      <div class="months">${cells}</div></article>`;
  }

  function costPanel() {
    return `<article class="panel"><div class="split panel-title"><h2>${t("Impatto dei costi","Cost sensitivity")}</h2>
      ${tag(t("Scenari","Scenarios")+" · "+model.scenarios.length)}</div><small>${t("Seleziona un costo per ricalcolare il confronto.","Choose a cost to update the comparison.")}</small>
      <div class="scenarios"><div class="scenario-row muted small"><span>${t("Costo","Cost")}</span><span>${name("dynamic")}</span><span>${name(state.benchmark)}</span><span>${t("Scarto","Spread")}</span></div>
      ${model.scenarios.map((s,i)=>{
        const net=last(s.paths.dynamic), comp=last(s.paths[state.benchmark]);
        return `<button data-scenario="${i}" aria-pressed="${i===state.scenario}" class="scenario-row">
          <span>${s.fee} bps</span><span class="${tone(net)}">${pct(net)}</span><span>${pct(comp)}</span><span>${pp(net-comp)}</span></button>`;
      }).join("")}</div></article>`;
  }

  function overview() {
    return kpis()+`<section class="grid">${graphPanel()}${gates()}</section>
      <section class="duo">${monthsPanel()}${costPanel()}</section>`;
  }

  const family = row => row.key.split("-")[0];
  const shortName = row => `${name(family(row))} · ${row.holding}${t("g","d")}`;
  const byKey = key => scenario().catalog.find(item=>item.key===key);

  function basket() {
    const s = scenario();
    const selected = [...state.selected].filter(([key])=>byKey(key));
    const total = sum(selected.map(([,w])=>w));
    const weights = selected.map(([key,w])=>[key,total ? w/total : 0]);
    const daily = days.map((_,i)=>sum(weights.map(([key,w])=>byKey(key).returns[i]*w)));
    const curve = compound(daily);
    return {curve,weights,total,net:last(curve),loss:Math.min(...drawdown(curve)),delta:last(curve)-last(s.paths.dynamic)};
  }

  function catalogRows() {
    const search=state.query.toLowerCase().trim();
    return scenario().catalog.filter(row=>
      (state.family==="all"||family(row)===state.family) &&
      [row.key,row.template,shortName(row)].join(" ").toLowerCase().includes(search)
    ).sort((a,b)=>{
      const k=state.sort;
      const diff = k === "key" ? shortName(a).localeCompare(shortName(b),state.lang,{numeric:true}) : (a[k]??-Infinity)-(b[k]??-Infinity);
      return (state.reverse ? -diff : diff) || a.key.localeCompare(b.key);
    });
  }

  function fillTable() {
    if (!$("results")) return;
    const rows=catalogRows();
    $("found").textContent=rows.length+" / "+scenario().catalog.length;
    $("results").innerHTML=rows.length ? rows.map(row=>{
      const label=shortName(row), active=state.selected.has(row.key);
      return `<tr class="${active?"chosen":""}">
        <td><button class="pick" data-add="${row.key}" aria-pressed="${active}" aria-label="${esc(label)}">${icon(active?"check":"plus",15)}</button></td>
        <td><button class="row-title" data-add="${row.key}"><strong>${label}</strong><small class="mono">${row.key}</small></button></td>
        <td>${spark(compound(row.returns),row.total>=0?colors.teal:colors.rose)}</td>
        <td>${row.entries}</td><td>${row.trainSharpe===null?"—":number(row.trainSharpe,3)}</td>
        <td class="${tone(row.total)}"><b>${pct(row.total)}</b></td><td>${pct(row.drawdown)}</td>
      </tr>`;
    }).join(""):`<tr><td class="empty" colspan="7">${t("Nessuna strategia corrisponde ai filtri.","No strategies match these filters.")}
        <button class="link" data-action="clear">${t("Azzera filtri","Reset filters")}</button></td></tr>`;
  }

  function basketPanel() {
    const result = basket();
    const sliders = result.weights.map(([key,part])=>`<div class="slider"><div class="split">
        <label for="weight-${key}">${shortName(byKey(key))}</label>
        <b id="pct-${key}" class="bright mono">${number(part*100,1)}%</b>
        <button data-add="${key}" class="btn ghost" aria-label="${t("Rimuovi","Remove")} ${key}">${icon("cross",15)}</button></div>
        <input id="weight-${key}" type="range" min="1" max="100" step="1" value="${state.selected.get(key)}" data-weight="${key}"></div>`).join("");
    return `<article class="panel basket"><div class="split panel-title"><h2>${t("Il mio paniere","My basket")}</h2>
      <button class="btn ghost" data-action="reset" title="${t("Ripristina","Reset")}" aria-label="${t("Ripristina paniere","Reset basket")}">${icon("reset")}</button></div>
      <small>${t("Pesi relativi, normalizzati al 100%.","Relative weights, normalised to 100%.")}</small>
      <div class="sliders">${sliders||`<div class="body">${t("Aggiungi una strategia dalla tabella. Finché il paniere è vuoto, resta tutto in liquidità.","Select a strategy below. An empty basket holds only cash.")}</div>`}</div>
      <div id="mixsummary"></div>
      <div class="split basket-actions"><button class="link" data-action="equal">${t("Pesi uguali","Equal weights")}</button>
      <button class="btn" data-export="basket">${icon("export",14)} CSV</button></div>
    </article>`;
  }

  function refreshBasket() {
    if (!$("mixsummary")) return;
    const result = basket();
    for(const [key,part] of result.weights) {
      $("pct-"+key).textContent=number(part*100,1)+"%";
      $("weight-"+key).setAttribute("aria-valuetext",number(part*100,1)+"%");
    }
    $("mixsummary").innerHTML=[
      [t("Rendimento netto","Net return"),pct(result.net),"bright"],
      [t("Perdita massima","Max drawdown"),pct(result.loss),"negative"],
      [t("Rispetto al dinamico","Relative to dynamic"),pp(result.delta),tone(result.delta)],
    ].map(([label,v,cls])=>`<div class="split mixrow"><span>${label}</span><b class="${cls}">${v}</b></div>`).join("");
    paintPlot();
  }

  function strategyPage() {
    const columns = [["key",t("Strategia","Strategy")],[null,t("Curva","Path")],["entries",t("Ingressi","Entries")],["trainSharpe",t("Sharpe iniziale","Train Sharpe")],["total",t("Netto","Net")],["drawdown",t("Perdita max","Max loss")]];
    return `<section class="grid">${graphPanel(true)}${basketPanel()}</section>
    <section class="panel list"><div class="split panel-title">
      <div class="flex"><h2>${t("Catalogo strategie","Strategy catalog")}</h2><span class="score" id="found"></span></div>
      <div class="row"><label class="search flex">${icon("search")}<input type="search" autocomplete="off" placeholder="${t("Cerca strategia","Find strategy")}" aria-label="${t("Cerca strategia","Find strategy")}" id="search" value="${esc(state.query)}"></label>
      ${select("family",[["all",t("Tutte le famiglie","All families")],...["MOM","REV","VOL"].map(k=>[k,name(k)])],state.family,t("Famiglia","Family"))}</div></div>
      <p class="body">${t("Aggiungi o rimuovi una riga per modificare il paniere. Lo Sharpe giornaliero è misurato prima del test. Le altre colonne riguardano il periodo di verifica.","Select rows to edit your basket. Daily Sharpe uses training data. The other columns describe the evaluation window.")}</p>
      <div class="table-wrap"><table><thead><tr><th>±</th>${columns.map(([key,txt])=>`<th ${key===state.sort?'aria-sort="'+(state.reverse?'descending':'ascending')+'"':""}>${key?`<button data-sort="${key}">${txt} ${state.sort===key?(state.reverse?"↓":"↑"):"↕"}</button>`:txt}</th>`).join("")}</tr></thead><tbody id="results"></tbody></table></div>
      <p class="note">${t("Il paniere personalizzato è esplorativo. Viene ribilanciato ogni giorno e non partecipa al test statistico del modello.","The custom basket is exploratory. It is rebalanced daily and is excluded from the model’s statistical test.")}</p>
    </section>`;
  }

  function regimePanel() {
    const s=scenario(), chosen=state.regime;
    const entries=Object.entries(s.baskets[chosen]);
    const allocation=sum(entries.map(([,w])=>w));
    const breakdown = regimesByCount.map(({key,count})=>{
      const share = count/days.length;
      const weight = sum(Object.values(s.baskets[key]));
      return `<button class="regime" aria-pressed="${key===chosen}" data-regime="${esc(key)}">
        <span class="flex"><i class="key" style="color:${colors[key]}"></i>${esc(name(key))}</span>
        <span class="bar"><i style="width:${100*share}%;background:${colors[key]}"></i></span>
        <span>${count}</span><span>${number(share*100,1)}%</span><span>${number(weight*100,0)}%</span></button>`;
    }).join("");
    const moves = returns(s.paths.dynamic);
    const active = moves.filter((_,i)=>model.regimes[i]===chosen);
    const total = last(compound(active));
    const first = days[model.regimes.indexOf(chosen)], final = days[model.regimes.lastIndexOf(chosen)];
    const basketRows = entries.map(([key,w])=>`<div class="split mixrow"><span>${shortName(byKey(key))}</span><b>${number(w*100,1)}%</b></div>`).join("");
    const namesInTime = model.regimes.filter((v,i,a)=>i && a[i-1]!==v).length;
    return `<section class="grid"><article class="panel">
      <div class="split panel-title"><h2>${t("Storia del mercato","Market history")}</h2>${tag(namesInTime+" "+t("cambi","switches"))}</div>
      <p class="body">${t("Ogni striscia rappresenta una seduta, classificata con i dati disponibili alla chiusura precedente.","Each stripe is one session classified using observations through the previous close.")}</p>
      <div class="timeline" aria-hidden="true">${model.regimes.map(key=>`<i style="background:${colors[key]};opacity:${chosen===key?1:.4}"></i>`).join("")}</div>
      <div class="split muted small"><span>${date(days[0])}</span><span>${date(last(days))}</span></div>
      <div class="line"></div>
      <div class="regime small muted"><span>${t("Regime","Regime")}</span><span></span><span>${t("Sedute","Days")}</span><span>${t("Quota","Share")}</span><span>${t("Peso","Weight")}</span></div>
      ${breakdown}
      <p class="note">${t("Seleziona un regime per vedere le strategie ammesse. Il peso indica la quota assegnata al paniere, prima della liquidità interna alle singole strategie.","Select a regime to see eligible strategies. Weight is the basket allocation before any cash held inside individual strategies.")}</p>
      </article>
      <article class="panel"><div class="over">${t("Composizione congelata","Frozen allocation")}</div>
      <h2 class="flex regime-title"><i class="key" style="color:${colors[chosen]}"></i>${esc(name(chosen))}</h2>
      <div class="muted small">${date(first)} – ${date(final)} · ${active.length} ${t("sedute","sessions")}</div>
      <div class="line"></div>
      ${basketRows || `<p class="body">${t("Nessuna strategia ammessa. In queste sedute il modello resta in liquidità.","No eligible strategies. The model stays in cash on these days.")}</p>`}
      <div class="split mixrow"><span>${t("Liquidità del modello","Model cash")}</span><b>${number(Math.max(0,1-allocation)*100,1)}%</b></div>
      <div class="split mixrow"><span>${t("Rendimento nelle sedute selezionate","Return across selected days")}</span><b class="${tone(total)}">${pct(total)}</b></div>
      </article></section>
      <article class="panel"><h2>${t("Quando entra in gioco il regime","How regimes enter the model")}</h2>
      <div class="flow">${[
        [t("Osserva","Observe"),t("Voto di maggioranza sui","Majority vote across")+" "+model.regimeSymbols+" "+t("titoli della mappa alla chiusura precedente.","symbols at the previous close.")],
        [t("Seleziona","Select"),t("Il modello sceglie il paniere definito nel periodo di addestramento. I pesi rimangono fissi per ciascun regime.","The model picks the basket defined during training. Weights stay fixed within each regime.")],
        [t("Misura","Measure"),t("Una posizione ridotta impiega metà del peso. La quota restante resta in liquidità a rendimento zero.","A reduced position uses half its weight. Remaining cash earns zero.")],
      ].map(([label,txt],i)=>`<div><span class="over bright">0${i+1}</span><h3>${label}</h3><p class="body">${txt}</p></div>`).join("")}</div></article>`;
  }

  function histogram() {
    const s=scenario(), p=s.trial.permutation, observed=last(s.paths.dynamic);
    const low=Math.min(observed,...p.totals), high=Math.max(observed,...p.totals);
    const span=high-low||1, bins=Array(22).fill(0);
    for(const v of p.totals) bins[Math.min(bins.length-1,Math.floor((v-low)*bins.length/span))]++;
    const max=Math.max(...bins), width=450/bins.length, marker=15+(observed-low)*450/span;
    return `<svg class="hist" viewBox="0 0 480 172" role="img" aria-label="${t("Distribuzione dei rendimenti con regimi traslati","Returns under circularly shifted labels")}">
      ${bins.map((v,i)=>`<rect x="${15+i*width}" y="${138-104*v/max}" width="${width-2}" height="${104*v/max}" rx="2" fill="${15+(i+.5)*width>=marker?"#858ee0":"#46516a"}"/>`).join("")}
      <path d="M${marker} 24V143" stroke="${colors.lime}" stroke-width="2"/>
      <text x="${Math.max(80,Math.min(402,marker))}" y="14" class="emph" text-anchor="middle">${t("Osservato","Observed")} ${pct(observed)}</text>
      <text x="15" y="160">${pct(low,1)}</text><text x="465" y="160" text-anchor="end">${pct(high,1)}</text>
    </svg>`;
  }

  function methodPanel() {
    const s=scenario(), perm=s.trial.permutation, pool=s.trial.pool;
    const explanations=[
      [t("Che cosa viene simulato?","What is simulated?"),
       t("Tre segnali osservati su finestre mobili di 252 sedute con almeno 126 osservazioni. Il momentum a 21 sedute supera il 90° percentile. Il ritorno a due sedute e la volatilità a cinque sedute scendono sotto il 10° percentile. Le soglie escludono la seduta del segnale. Ogni regola viene provata con durate di 5, 20, 45 e 90 sedute.",
         "Three signals use rolling 252-session windows with at least 126 observations. Momentum uses the top decile of 21-session returns. Reversion and low volatility use the bottom decile of two-session returns and five-session volatility. Thresholds exclude the signal day. Each rule has 5, 20, 45 and 90-session variants.")],
      [t("Come sono trattati prezzi e costi?","How are prices and fees treated?"),
       t("Il segnale alla chiusura entra alla chiusura successiva. La prima variazione di prezzo è quella della seduta seguente. Ogni titolo dispone di una quota uguale, con una sola posizione aperta per strategia e titolo. Il costo è addebitato metà all’ingresso e metà all’uscita. Il modello non stima slippage aggiuntivo, costi del cambio di paniere, imposte o interessi sulla liquidità.",
         "A close signal enters at the next close and starts accruing price moves the following session. Each symbol has an equal budget and one open position per strategy. Half the round-trip cost applies on each side. The model omits additional slippage, basket switching costs, taxes and cash interest.")],
      [t("Quali confronti sono disponibili?","What are the benchmarks?"),
       t("Pesi uguali combina tutte le strategie ammissibili. Top fisso mantiene le migliori per Sharpe giornaliero prima del test. Mix fisso media i pesi dei panieri dei regimi, inclusa la liquidità. Stessa quota combina tutte le strategie a pesi uguali e conserva la quota di liquidità del modello. Tutti i confronti usano gli stessi giorni e costi.",
         "Equal weights combines all eligible strategies. Fixed top holds the best by pre-test daily Sharpe. Fixed blend averages all frozen regime baskets including cash. Same budget combines all strategies equally and matches the model’s cash allocation. Every comparison uses the same dates and fees.")],
      [t("Quali sono i limiti?","What are the limitations?"),
       t("Il campione è piccolo e selezionato. Mancano un universo storico completo e una copertura sistematica dei titoli delistati. Le simulazioni usano le chiusure archiviate, senza verifica indipendente delle rettifiche. Le diverse prove sui costi sono esplorative. Il risultato non autorizza operazioni reali o simulate presso un broker.",
         "The sample is small and selected. It lacks a complete point-in-time universe and systematic coverage of delistings. Archived closes are used without independent verification of adjustments. Fee scenarios are exploratory. Results do not authorize live or paper trading.")],
    ];
    return `<section class="duo"><article class="panel">
      <div class="split panel-title"><h2>${t("Il cambio di regime aiuta?","Does switching help?")}</h2>${tag("p = "+number(perm.p_value,3),"warn")}</div>
      <p class="body">${t("Spostiamo nel tempo l’intera sequenza di regimi, mantenendo fissi i pesi, e confrontiamo i risultati.","We shift the regime sequence in time while keeping basket weights fixed and compare the results.")}</p>
      ${histogram()}
      <p class="body"><b>${perm.exceedances} / ${perm.n}</b> ${t("rotazioni eguagliano o superano il risultato osservato.","shifts matched or beat the observed result.")}</p>
      <div class="formula mono">p = (1 + ${perm.exceedances}) / (1 + ${perm.n}) = ${number(perm.p_value,4)}</div>
      <p class="note">${t("Rotazioni distinte, senza la sequenza originale. Questo test riguarda il tempismo e dipende dall’ipotesi di scambiabilità delle rotazioni.","Distinct offsets exclude the original sequence. This test concerns timing and assumes the shifts are exchangeable.")}</p>
    </article>
    <article class="panel"><h2>${t("Dati e riproducibilità","Data and reproducibility")}</h2>
      <div class="line"></div>
      ${[
       [t("Addestramento","Training"),date(model.start)+" – "+date(model.trainingEnd)],
       [t("Verifica","Evaluation"),date(days[0])+" – "+date(last(days))],
       [t("Sedute di addestramento","Training sessions"),pool.in_sample_periods],
       [t("Strategie distinte","Distinct strategies"),pool.components_after_dedup],
       [t("Sedute in sola liquidità","Cash-only sessions"),s.trial.cash_only_periods],
       [t("Rotazioni distinte","Circular shifts"),perm.n],
       [t("Seme casuale","Random seed"),s.trial.config.permutation_seed],
       [t("Costo per operazione completa","Round-trip cost"),s.fee+" bps"],
       [t("Protocollo","Protocol"),model.protocol],
      ].map(([label,v])=>`<div class="split mixrow"><span>${label}</span><b>${esc(v)}</b></div>`).join("")}
      <div class="ticker-row">${model.symbols.map(sym=>tag(esc(sym))).join("")}</div>
      <small>${t("Il JSON include gli hash SHA-256 dei due file sorgente e i pesi per regime.","The JSON includes SHA-256 hashes of both sources and weights by regime.")}</small>
    </article></section>
    <section class="duo">${explanations.map(([q,a])=>`<article class="panel explainer"><h2>${q}</h2><p class="body">${a}</p></article>`).join("")}</section>`;
  }

  function download(kind) {
    if (kind==="print") {window.print();return;}
    const s=scenario();
    let content, type="csv";
    const csv=rows=>rows.map(row=>row.map(cell=>{
      const text=cell===null?"":String(cell);
      const safe=typeof cell==="string"&&/^[=+@\-\t\r]/.test(cell)?"'"+text:text;
      return /[",\r\n]/.test(safe)?'"'+safe.replaceAll('"','""')+'"':safe;
    }).join(",")).join("\r\n");
    if (kind==="report") {
      type="json";
      const {scenarios,...common}=model;
      const custom=basket();
      content=JSON.stringify({...common,scenario:s,customBasket:{
        exploratory:true, weights:Object.fromEntries(custom.weights), curve:custom.curve,
      }},null,2);
    } else if (kind==="catalog") {
      const fields=["key","template","holding","entries","exposure","trainSharpe","total","drawdown"];
      content=csv([["fee_bps",...fields],...s.catalog.map(row=>[s.fee,...fields.map(f=>row[f])])]);
    } else {
      const series=kind==="basket"?{custom:basket().curve,dynamic:s.paths.dynamic}:s.paths;
      const weights=kind==="basket"?basket().weights:[];
      content=csv([["date","regime","fee_bps",...Object.keys(series),...weights.map(([key])=>"weight_"+key)],
        ...days.map((day,i)=>[day,model.regimes[i],s.fee,...Object.values(series).map(values=>values[i]),...weights.map(([,w])=>w)])]);
    }
    const blob=new Blob([content],{type:type==="json"?"application/json":"text/csv;charset=utf-8"});
    const url=URL.createObjectURL(blob);
    const anchor=document.createElement("a");
    anchor.href=url;
    anchor.download=`adaptive-equity-${kind}-${model.cutoff}-${s.fee}bps.${type}`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
    announce(t("File preparato","File prepared")+" · "+anchor.download);
  }

  let messageTimer;
  function announce(message) {
    clearTimeout(messageTimer);
    $("notice").textContent=message;
    messageTimer=setTimeout(()=>{$("notice").textContent="";},2600);
  }

  function resetBasket() {
    state.selected=new Map(scenario().top.slice(0,3).map(key=>[key,50]));
  }

  function render() {
    if (observer) observer.disconnect();
    document.documentElement.lang=state.lang;
    const content = {overview,strategies:strategyPage,regimes:regimePanel,method:methodPanel}[state.page]();
    host.innerHTML=header()+`<main class="wrap page" tabindex="-1" id="content">${intro()}${content}</main>
      <footer class="wrap footer"><span>${icon("lock",14)}${t("Simulazione storica · Nessuna operazione reale o su conto demo","Historical simulation · No live or paper trading")}</span>
      <span>${t("Archivio locale","Local archive")} · ${esc(model.protocol)} <a href="https://github.com/PerfectPoH/adaptive-equity-trading-lab" target="_blank" rel="noopener noreferrer">GitHub ↗</a></span></footer>`;
    if(state.page==="strategies"){fillTable();refreshBasket();}
    else if(state.page==="overview") paintPlot();
  }

  function hideMenu() {
    $("exportmenu").hidden=true;
    $("export").setAttribute("aria-expanded","false");
  }
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape" && !$("exportmenu").hidden){hideMenu();$("export").focus();}
  });
  document.addEventListener("click",event=>{
    const button=event.target.closest("button");
    if(!button || button.dataset.action!=="export")hideMenu();
    if(!button) return;
    const d=button.dataset;
    if(d.action==="export"){
      const show=$("exportmenu").hidden;
      $("exportmenu").hidden=!show;
      $("export").setAttribute("aria-expanded",String(show));
      return;
    }
    if(d.export) {download(d.export);return;}
    const key = Object.keys(d)[0];
    const restoreFocus = document.activeElement===button;
    if(d.page){
      state.page=d.page;
      state.measure="equity";
      render();
      window.scrollTo({top:0,behavior:"instant"});
      if(restoreFocus) $("content").focus({preventScroll:true});
      return;
    }
    if(d.action==="language")state.lang=t("en","it");
    else if(d.scenario!==undefined)state.scenario=Number(d.scenario);
    else if(d.measure)state.measure=d.measure;
    else if(d.sort){
      state.reverse=state.sort===d.sort?!state.reverse:d.sort!=="key";
      state.sort=d.sort;
    }else if(d.action==="reset")resetBasket();
    else if(d.action==="equal")state.selected.forEach((v,k)=>state.selected.set(k,50));
    else if(d.action==="clear"){state.query="";state.family="all";}
    else if(d.add){
      if(state.selected.has(d.add))state.selected.delete(d.add);
      else state.selected.set(d.add,50);
    }else if(d.regime)state.regime=d.regime;
    else return;
    const scroll=window.scrollY;
    render();
    window.scrollTo({top:scroll,behavior:"instant"});
    if(restoreFocus) {
      const next=[...document.querySelectorAll("button")].find(b=>b.dataset[key]===d[key]&&b.className===button.className);
      if(next) next.focus({preventScroll:true});
    }
  });
  host.addEventListener("input",event=>{
    const input=event.target;
    if(input.id==="search"){state.query=input.value;fillTable();}
    if(input.dataset.weight){state.selected.set(input.dataset.weight,Number(input.value));refreshBasket();}
  });
  host.addEventListener("change",event=>{
    if(event.target.id==="compare"){
      state.benchmark=event.target.value;
      render();
      $("compare").focus({preventScroll:true});
    }else if(event.target.id==="family"){state.family=event.target.value;fillTable();}
  });

  resetBasket();
  render();
})();
