// Second engine test: COHORT (storm) regime + imbalance, headless.
const { Engine, policyList, defaultConfig, DT } = require("./../engine.js");

const fail = (msg) => { console.error("FAIL: " + msg); process.exit(1); };

/** Engine.run, keeping every link event (Engine.events only holds the last tick's). */
function runLogged(e, simSeconds) {
    const log = [];
    const target = Math.round(simSeconds / DT);
    while (e.tickCount < target) {
        e.tick();
        for (const ev of e.events) log.push({ t: ev.t, kind: ev.kind, edge: ev.edge });
    }
    return log;
}

/** COHORT sub-mode semantics on the link timeline (the same for every policy). */
function checkCohort(label, cfg, log) {
    const atStorm = (t) => {
        const k = Math.round(t / cfg.cohortPeriod);
        return k >= 1 && Math.abs(t - k * cfg.cohortPeriod) < DT / 2;
    };
    const downs = log.filter(ev => ev.kind === "down");
    const between = downs.filter(ev => !atStorm(ev.t));
    const ups = log.filter(ev => ev.kind === "up").length;
    const members = Math.max(1, Math.round(cfg.cohortFraction * cfg.numEdges));
    if (ups < members) fail(label + " vacuous: the first storm's members never reconnected");
    if (cfg.cohortStormsOnly) {
        if (between.length > 0) fail(label + " storms-only: edge " + between[0].edge + " dropped at t="
            + between[0].t + " outside a storm");
    } else if (between.length === 0) {
        fail(label + " storms + scattered: no scattered drop between storms (sub-mode not exercised)");
    } else {
        // A member's clock starts after the calm spell: its first drop after a storm reconnect is
        // one up-spell later, not exactly cohortScatterDelay (the members must not drop in sync).
        const gaps = [], lastDown = {}, lastUp = {};
        for (const ev of log) {
            if (ev.kind === "down") {
                if (!atStorm(ev.t) && lastUp[ev.edge] !== undefined && atStorm(lastDown[ev.edge]))
                    gaps.push(ev.t - lastUp[ev.edge]);
                lastDown[ev.edge] = ev.t;
            } else lastUp[ev.edge] = ev.t;
        }
        if (gaps.length === 0) fail(label + " vacuous: no storm member dropped again between storms");
        gaps.sort((a, b) => a - b);
        const median = gaps[Math.floor(gaps.length / 2)];
        if (median <= cfg.cohortScatterDelay + 1) fail(label + " members drop again in sync: median gap "
            + median.toFixed(1) + " s after a storm reconnect, cohortScatterDelay = " + cfg.cohortScatterDelay + " s");
    }
    return "  links: " + downs.length + " drops (" + between.length + " between storms), " + ups + " reconnects";
}

for (const cfgTweak of [
    (c) => { c.outageMode = "COHORT"; },
    (c) => { c.outageMode = "COHORT"; c.cohortStormsOnly = false; c.cohortScatterDelay = 90; },
    (c) => { c.outageMode = "COHORT"; c.cohortStormsOnly = false; c.cohortScatterDelay = 0; },
    (c) => { c.imbalance = "DOMINANT"; c.numEdges = 10; },
    (c) => { c.loadFactor = 1.1; },
    (c) => { c.outageMode = "COHORT"; c.loadFactor = 1.1; c.imbalance = "ZIPF"; c.numEdges = 16; }
]) {
    const cfg = defaultConfig();
    cfgTweak(cfg);
    const cohort = cfg.outageMode === "COHORT";
    cfg.simDuration = cohort ? 600 : 120;   // COHORT: four storms restore inside the window
    cfg.seed = 11;
    const label = JSON.stringify([cfg.outageMode, cfg.imbalance, cfg.loadFactor, cfg.numEdges,
        cohort ? cfg.cohortStormsOnly : null]);
    let rows = [];
    let timeline = null;
    for (const p of policyList()) {
        try {
            const e = new Engine(cfg, p.key);
            const log = runLogged(e, cfg.simDuration + 5 + 1);
            const key = JSON.stringify(log);
            if (timeline === null) timeline = key;
            else if (key !== timeline) fail(label + " link timeline parity " + p.key);
            rows.push([e, e.summary(), log]);
        } catch (ex) {
            fail(label + " policy " + p.key + " threw: " + ex.message + "\n" + ex.stack);
        }
    }
    const ref = rows[0][1];
    for (const [e, s] of rows) {
        if (s.genNew !== ref.genNew) fail(label + " genNew parity " + e.policy.key);
        if (s.genBack !== ref.genBack) fail(label + " genBack parity " + e.policy.key);
        if (s.outages !== ref.outages) fail(label + " outage parity " + e.policy.key);
        if (s.delivNew + s.leftNew !== s.genNew) fail(label + " new conservation " + e.policy.key);
        if (s.delivBack + s.leftBack !== s.genBack) fail(label + " back conservation " + e.policy.key);
    }
    const links = cohort ? checkCohort(label, cfg, rows[0][2]) : "";
    console.log("OK " + label + links + "  backDelay means: " + rows.map(r => r[1].policy + "=" + r[1].backDelayMean.toFixed(1)).join(" "));
}
console.log("ALL VARIANTS PASS");
