(function () {
  "use strict";

  const NOTES = {
    scope:
      "Projects 5-year rate-base roll-forwards, earned ROE after regulatory lag, and FFO/Debt credit cushions across 6 representative utility and IPP archetypes anchored to live Treasury and BBB corporate debt yields.",
    desk:
      "Built for utility credit, fixed-income research, project finance, and equity valuation desks testing how CapEx acceleration, interest rate shocks, and regulatory lag affect downgrade triggers and fair multiples.",
    limits:
      "Archetypes model representative public regulatory frameworks rather than issuer-specific rate orders or nuclear decommissioning trusts. Merchant IPP cash flows reflect normalized mid-cycle margins rather than single-year scarcity spikes.",
  };

  let universe = null;
  let activeId = "SE_IOU";
  let activeRegime = "baseline";

  const overrides = {
    roe: null,
    lag: null,
    capex: null,
    eq: null,
  };

  function computeAdjusted(arch, regimeKey) {
    const baseReg = arch.regimes[regimeKey];
    const ust = universe.ust_10y_pct;
    const rateAdd = regimeKey === "rates" ? 1.0 : 0.0;
    const lagAdd = regimeKey === "lag" ? 0.75 : 0.0;
    const capexMult = regimeKey === "lag" ? 1.15 : 1.0;

    const allowedRoe = overrides.roe !== null ? overrides.roe : arch.allowed_roe;
    const regLag = overrides.lag !== null ? overrides.lag : arch.reg_lag;
    const capexPct = overrides.capex !== null ? overrides.capex : arch.capex_pct_rb;
    const eqPct = overrides.eq !== null ? overrides.eq : arch.eq_pct;
    const debtPct = 100 - eqPct;

    const earnedRoe = Math.max(4.5, allowedRoe - regLag - lagAdd);
    const cod = baseReg.cost_of_debt;
    const wacc = (eqPct / 100) * earnedRoe + (debtPct / 100) * cod * 0.79;

    const years = [];
    let rb = arch.rb0_b;
    let debt = rb * (debtPct / 100);

    for (let y = 1; y <= 5; y++) {
      const capex = rb * (capexPct / 100) * capexMult;
      const depr = rb * (arch.depr_pct_rb / 100);
      const eqBase = rb * (eqPct / 100);
      const netInc = eqBase * (earnedRoe / 100);
      const interest = debt * (cod / 100);
      const ffo = netInc + depr + rb * 0.011 - (regimeKey === "rates" ? interest * 0.06 : 0);
      const ebitda = ffo + interest + netInc * 0.22;
      const ffoDebt = (ffo / Math.max(debt, 0.1)) * 100;
      const dscr = (ffo + interest) / Math.max(interest + debt * 0.045, 0.1);
      const intCov = ebitda / Math.max(interest, 0.05);
      const cushionBps = Math.round((ffoDebt - arch.ffo_trigger) * 100);

      years.push({
        year: `Y${y}`,
        rb,
        capex,
        debt,
        ffo,
        ebitda,
        ffoDebt,
        cushionBps,
        dscr,
        intCov,
      });

      rb = rb + capex - depr;
      const debtShare = debtPct / 100 + (regimeKey === "lag" ? 0.06 : 0);
      debt = debt + capex * Math.min(0.85, debtShare);
    }

    const cagr = (Math.pow(years[4].rb / Math.max(years[0].rb, 0.1), 1 / 4) - 1) * 100;
    const ke = ust + rateAdd + arch.erp_pct;
    const g = Math.min(cagr * 0.85, ke - 2.2);
    const pRb = Math.max(0.85, (earnedRoe - g) / Math.max(ke - g, 1.8));
    const pe = pRb / Math.max(earnedRoe / 100, 0.03);
    const tsr = arch.div_yield + cagr * 0.95;

    return {
      allowedRoe,
      earnedRoe,
      roeSpreadUst: earnedRoe - (ust + rateAdd),
      eqPct,
      debtPct,
      cod,
      wacc,
      cagr,
      pRb,
      pe,
      tsr,
      years,
      y1: years[0],
    };
  }

  function syncSlidersToArch(arch) {
    if (overrides.roe === null) {
      document.getElementById("sl-roe").value = String(arch.allowed_roe);
      document.getElementById("val-roe").textContent = `${arch.allowed_roe.toFixed(1)}% (default)`;
    }
    if (overrides.lag === null) {
      document.getElementById("sl-lag").value = String(arch.reg_lag);
      document.getElementById("val-lag").textContent = `${arch.reg_lag.toFixed(2)}% (default)`;
    }
    if (overrides.capex === null) {
      document.getElementById("sl-capex").value = String(arch.capex_pct_rb);
      document.getElementById("val-capex").textContent = `${arch.capex_pct_rb.toFixed(1)}% (default)`;
    }
    if (overrides.eq === null) {
      document.getElementById("sl-eq").value = String(arch.eq_pct);
      document.getElementById("val-eq").textContent = `${arch.eq_pct.toFixed(0)}% (default)`;
    }
  }

  function renderStrip() {
    const strip = document.getElementById("u-strip");
    strip.innerHTML = "";
    universe.archetypes.forEach((a) => {
      const m = computeAdjusted(a, activeRegime);
      const isAct = a.id === activeId;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hub-tile" + (isAct ? " active" : "");
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", String(isAct));
      btn.innerHTML = `
        <div class="hub-tile-top mono">
          <span>${a.rating}</span>
          <span>${m.y1.ffoDebt.toFixed(1)}%</span>
        </div>
        <div class="hub-tile-name">${a.short}</div>
      `;
      btn.addEventListener("click", () => {
        activeId = a.id;
        overrides.roe = null;
        overrides.lag = null;
        overrides.capex = null;
        overrides.eq = null;
        renderAll();
      });
      strip.appendChild(btn);
    });
  }

  function renderRbChart(arch, m) {
    const W = 680;
    const H = 285;
    const pad = { top: 22, right: 52, bottom: 30, left: 48 };
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    const maxRb = Math.max(...m.years.map((x) => x.rb)) * 1.15;
    const maxFfo = Math.max(...m.years.map((x) => x.ffoDebt), arch.ffo_trigger) * 1.2;
    const xS = (i) => pad.left + ((i + 0.5) / 5) * plotW;
    const yRb = (v) => pad.top + plotH - (v / maxRb) * plotH;
    const yFfo = (v) => pad.top + plotH - (v / maxFfo) * plotH;

    const bars = m.years
      .map((pt, i) => {
        const cx = xS(i);
        const y1 = yRb(pt.rb);
        const h1 = pad.top + plotH - y1;
        const y2 = yRb(pt.capex);
        const h2 = pad.top + plotH - y2;
        return `
          <rect x="${(cx - 26).toFixed(1)}" y="${y1.toFixed(1)}" width="24" height="${h1.toFixed(1)}" fill="#142921" />
          <rect x="${(cx + 2).toFixed(1)}" y="${y2.toFixed(1)}" width="24" height="${h2.toFixed(1)}" fill="#D9D4CD" />
          <text x="${cx.toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="#52605A">${pt.year}</text>
        `;
      })
      .join("");

    const ffoPath = m.years
      .map((pt, i) => `${i === 0 ? "M" : "L"}${xS(i).toFixed(1)},${yFfo(pt.ffoDebt).toFixed(1)}`)
      .join(" ");
    const yTrig = yFfo(arch.ffo_trigger).toFixed(1);

    document.getElementById("rb-chart").innerHTML = `
      <svg id="rb-svg" viewBox="0 0 ${W} ${H}">
        <line x1="${pad.left}" y1="${pad.top}" x2="${W - pad.right}" y2="${pad.top}" stroke="#E3DFDA" />
        <line x1="${pad.left}" y1="${pad.top + plotH}" x2="${W - pad.right}" y2="${pad.top + plotH}" stroke="#D4CFC9" />
        ${bars}
        <line x1="${pad.left}" y1="${yTrig}" x2="${W - pad.right}" y2="${yTrig}" stroke="#991B1B" stroke-width="1.3" stroke-dasharray="4 3" />
        <path d="${ffoPath}" fill="none" stroke="#B45309" stroke-width="2.4" />
        <circle id="rb-dot" cx="${xS(0).toFixed(1)}" cy="${yFfo(m.years[0].ffoDebt).toFixed(1)}" r="5" fill="#B45309" stroke="#FAF9F6" stroke-width="2" />
        <text x="${pad.left - 8}" y="${pad.top + 4}" text-anchor="end" font-size="11" fill="#52605A">$${maxRb.toFixed(0)}B</text>
        <text x="${pad.left - 8}" y="${pad.top + plotH}" text-anchor="end" font-size="11" fill="#52605A">$0</text>
        <text x="${W - pad.right + 6}" y="${pad.top + 4}" text-anchor="start" font-size="11" fill="#B45309">${maxFfo.toFixed(0)}%</text>
        <text x="${W - pad.right + 6}" y="${yTrig}" text-anchor="start" font-size="10" fill="#991B1B">Min ${arch.ffo_trigger}%</text>
      </svg>
    `;

    const svg = document.getElementById("rb-svg");
    const setYr = (idx) => {
      const pt = m.years[idx];
      document.getElementById("rb-dot").setAttribute("cx", xS(idx).toFixed(1));
      document.getElementById("rb-dot").setAttribute("cy", yFfo(pt.ffoDebt).toFixed(1));
      document.getElementById("rb-readout").textContent =
        `${pt.year} Forecast | Rate Base $${pt.rb.toFixed(1)}B | CapEx $${pt.capex.toFixed(1)}B | FFO/Debt ${pt.ffoDebt.toFixed(1)}% (${pt.cushionBps >= 0 ? "+" : ""}${pt.cushionBps} bps vs. trigger)`;
    };
    setYr(0);
    svg.addEventListener("pointermove", (e) => {
      const r = svg.getBoundingClientRect();
      const rel = ((e.clientX - r.left) / r.width) * W;
      const idx = Math.max(0, Math.min(4, Math.floor(((rel - pad.left) / plotW) * 5)));
      setYr(idx);
    });
  }

  function renderPeerChart() {
    const W = 580;
    const H = 220;
    const pad = { top: 18, right: 16, bottom: 28, left: 42 };
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    const rows = universe.archetypes.map((a) => ({ a, m: computeAdjusted(a, activeRegime) }));
    const maxV = Math.max(...rows.map((x) => x.m.y1.ffoDebt), 25) * 1.12;
    const xS = (i) => pad.left + ((i + 0.5) / rows.length) * plotW;
    const yS = (v) => pad.top + plotH - (v / maxV) * plotH;

    const bars = rows
      .map((r, i) => {
        const cx = xS(i);
        const bw = 34;
        const y = yS(r.m.y1.ffoDebt);
        const h = pad.top + plotH - y;
        const isAct = r.a.id === activeId;
        const fill = isAct ? "#142921" : r.m.y1.ffoDebt < r.a.ffo_trigger ? "#C89D9D" : "#D9D4CD";
        const yT = yS(r.a.ffo_trigger);
        return `
          <rect x="${(cx - bw / 2).toFixed(1)}" y="${y.toFixed(1)}" width="${bw}" height="${h.toFixed(1)}" fill="${fill}" />
          <line x1="${(cx - bw / 2 - 4).toFixed(1)}" y1="${yT.toFixed(1)}" x2="${(cx + bw / 2 + 4).toFixed(1)}" y2="${yT.toFixed(1)}" stroke="#B45309" stroke-width="2" />
          <text x="${cx.toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="10" fill="#52605A">${r.a.short}</text>
        `;
      })
      .join("");

    document.getElementById("peer-chart").innerHTML = `
      <svg id="peer-svg" viewBox="0 0 ${W} ${H}">
        <line x1="${pad.left}" y1="${pad.top}" x2="${W - pad.right}" y2="${pad.top}" stroke="#E3DFDA" />
        <line x1="${pad.left}" y1="${pad.top + plotH}" x2="${W - pad.right}" y2="${pad.top + plotH}" stroke="#D4CFC9" />
        ${bars}
        <text x="${pad.left - 6}" y="${pad.top + 4}" text-anchor="end" font-size="11" fill="#52605A">${maxV.toFixed(0)}%</text>
        <text x="${pad.left - 6}" y="${pad.top + plotH}" text-anchor="end" font-size="11" fill="#52605A">0%</text>
      </svg>
    `;

    const svg = document.getElementById("peer-svg");
    const setPeer = (idx) => {
      const r = rows[idx];
      document.getElementById("peer-readout").textContent =
        `${r.a.name} | FFO/Debt ${r.m.y1.ffoDebt.toFixed(1)}% vs. ${r.a.ffo_trigger}% trigger (${r.m.y1.cushionBps >= 0 ? "+" : ""}${r.m.y1.cushionBps} bps) | Debt/Cap ${r.m.debtPct.toFixed(0)}%`;
    };
    setPeer(universe.archetypes.findIndex((x) => x.id === activeId));
    svg.addEventListener("pointermove", (e) => {
      const rect = svg.getBoundingClientRect();
      const rel = ((e.clientX - rect.left) / rect.width) * W;
      const idx = Math.max(0, Math.min(rows.length - 1, Math.floor(((rel - pad.left) / plotW) * rows.length)));
      setPeer(idx);
    });
  }

  function renderWaccBars(m) {
    const items = [
      { label: "Earned ROE (Post-Lag)", val: m.earnedRoe, color: "#142921" },
      { label: "After-Tax Regulatory WACC", val: m.wacc, color: "#B45309" },
      { label: "Embedded Cost of Debt", val: m.cod, color: "#78716C" },
    ];
    const maxVal = Math.max(...items.map((x) => x.val), 12);
    document.getElementById("wacc-bars").innerHTML = items
      .map(
        (it) => `
        <div>
          <div class="bar-row-top">
            <span class="strong">${it.label}</span>
            <span class="mono strong">${it.val.toFixed(2)}%</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${Math.max(5, (it.val / maxVal) * 100).toFixed(1)}%;background:${it.color};"></div>
          </div>
        </div>
      `
      )
      .join("");
  }

  function renderTables(activeArch, activeM) {
    const compBody = document.getElementById("compare-tbody");
    compBody.innerHTML = "";
    universe.archetypes.forEach((a) => {
      const m = computeAdjusted(a, activeRegime);
      const tr = document.createElement("tr");
      tr.className = "clickable" + (a.id === activeId ? " active-row" : "");
      tr.innerHTML = `
        <td>${a.name}</td>
        <td class="mono">${a.rating}</td>
        <td class="num mono">${m.eqPct.toFixed(0)}%</td>
        <td class="num mono">${m.earnedRoe.toFixed(1)}%</td>
        <td class="num mono">${m.wacc.toFixed(2)}%</td>
        <td class="num mono green">${m.cagr.toFixed(1)}%</td>
        <td class="num mono">${m.y1.ffoDebt.toFixed(1)}%</td>
        <td class="num mono ${m.y1.cushionBps >= 0 ? "green" : "red"}">${m.y1.cushionBps >= 0 ? "+" : ""}${m.y1.cushionBps} bps</td>
        <td class="num mono">${m.pRb.toFixed(2)}x</td>
        <td class="num mono">${m.pe.toFixed(1)}x</td>
      `;
      tr.addEventListener("click", () => {
        activeId = a.id;
        overrides.roe = null;
        overrides.lag = null;
        overrides.capex = null;
        overrides.eq = null;
        renderAll();
      });
      compBody.appendChild(tr);
    });

    const schedBody = document.getElementById("schedule-tbody");
    schedBody.innerHTML = activeM.years
      .map(
        (pt) => `
        <tr>
          <td class="mono strong">${pt.year}</td>
          <td class="num mono">$${pt.rb.toFixed(2)}B</td>
          <td class="num mono">$${pt.capex.toFixed(2)}B</td>
          <td class="num mono">$${pt.debt.toFixed(2)}B</td>
          <td class="num mono">$${pt.ffo.toFixed(2)}B</td>
          <td class="num mono">$${pt.ebitda.toFixed(2)}B</td>
          <td class="num mono">${pt.ffoDebt.toFixed(1)}%</td>
          <td class="num mono ${pt.cushionBps >= 0 ? "green" : "red"}">${pt.cushionBps >= 0 ? "+" : ""}${pt.cushionBps}</td>
          <td class="num mono">${pt.dscr.toFixed(2)}x</td>
          <td class="num mono">${pt.intCov.toFixed(1)}x</td>
        </tr>
      `
      )
      .join("");
  }

  function renderAll() {
    if (!universe) return;
    const arch = universe.archetypes.find((a) => a.id === activeId) || universe.archetypes[0];
    syncSlidersToArch(arch);
    const m = computeAdjusted(arch, activeRegime);

    document.getElementById("spec-rates").textContent =
      `10Y UST ${universe.ust_10y_pct.toFixed(2)}% \u00B7 BBB OAS ${universe.bbb_oas_pct.toFixed(2)}%`;
    document.getElementById("footer-source").textContent =
      `Source: ${universe.data_source} | Rate Date: ${universe.ust_date}`;

    document.getElementById("u-title").innerHTML =
      `${arch.name} <span class="mono copper hub-code">${arch.code}</span>`;
    document.getElementById("u-sub").innerHTML =
      `${arch.jurisdiction} &nbsp;&middot;&nbsp; ${m.eqPct.toFixed(0)}% Equity / ${m.debtPct.toFixed(0)}% Debt &nbsp;&middot;&nbsp; Allowed ROE <span class="mono strong">${m.allowedRoe.toFixed(1)}%</span> &nbsp;&middot;&nbsp; Rating: ${arch.rating}`;

    document.getElementById("d-roe").textContent = `${m.earnedRoe.toFixed(1)}%`;
    document.getElementById("d-allow").textContent = `Allowed ${m.allowedRoe.toFixed(1)}%`;
    document.getElementById("d-spread-ust").textContent = `+${m.roeSpreadUst.toFixed(1)}% over 10Y UST`;

    document.getElementById("d-ffo").textContent = `${m.y1.ffoDebt.toFixed(1)}%`;
    document.getElementById("d-trig").textContent = `vs. ${arch.ffo_trigger.toFixed(1)}% downgrade trigger`;
    const cushEl = document.getElementById("d-cush");
    cushEl.textContent = `${m.y1.cushionBps >= 0 ? "+" : ""}${m.y1.cushionBps} bps cushion`;
    cushEl.className = `mono ledger-sub-val ${m.y1.cushionBps >= 0 ? "green" : "red"}`;

    document.getElementById("d-pe").textContent = `${m.pe.toFixed(1)}x`;
    document.getElementById("d-prb").textContent = `${m.pRb.toFixed(2)}x Rate Base`;

    document.getElementById("d-dscr").textContent = `${m.y1.dscr.toFixed(2)}x`;
    document.getElementById("d-cod").textContent = `Cost of debt ${m.cod.toFixed(2)}%`;
    document.getElementById("d-intcov").textContent = `EBITDA/Int ${m.y1.intCov.toFixed(1)}x`;

    document.getElementById("d-tsr").textContent = `${m.tsr.toFixed(1)}%`;
    document.getElementById("d-div").textContent = `Yield ${arch.div_yield.toFixed(1)}% \u00B7 g ${m.cagr.toFixed(1)}%`;

    document.getElementById("c-eq").textContent = `${m.eqPct.toFixed(0)}%`;
    document.getElementById("c-cagr").textContent = `${m.cagr.toFixed(1)}%`;
    document.getElementById("c-pay").textContent = `${arch.payout_pct.toFixed(0)}%`;
    document.getElementById("desk-thesis").innerHTML =
      `<strong class="strong">Credit &amp; valuation thesis:</strong> ${arch.desk_thesis}`;

    renderStrip();
    renderRbChart(arch, m);
    renderPeerChart();
    renderWaccBars(m);
    renderTables(arch, m);
  }

  function wireControls() {
    document.querySelectorAll(".note-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".note-tab").forEach((t) => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");
        document.getElementById("note-body").textContent = NOTES[tab.dataset.note];
      });
    });

    document.querySelectorAll(".regime-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeRegime = btn.dataset.regime;
        document.querySelectorAll(".regime-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        renderAll();
      });
    });

    document.querySelectorAll(".wb-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".wb-tab").forEach((t) => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        document.querySelectorAll(".wb-panel").forEach((p) => p.classList.remove("active"));
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");
        document.getElementById(`wb-${tab.dataset.wb}`).classList.add("active");
      });
    });

    document.getElementById("sl-roe").addEventListener("input", (e) => {
      overrides.roe = parseFloat(e.target.value);
      document.getElementById("val-roe").textContent = `${overrides.roe.toFixed(1)}%`;
      renderAll();
    });

    document.getElementById("sl-lag").addEventListener("input", (e) => {
      overrides.lag = parseFloat(e.target.value);
      document.getElementById("val-lag").textContent = `${overrides.lag.toFixed(2)}%`;
      renderAll();
    });

    document.getElementById("sl-capex").addEventListener("input", (e) => {
      overrides.capex = parseFloat(e.target.value);
      document.getElementById("val-capex").textContent = `${overrides.capex.toFixed(1)}%`;
      renderAll();
    });

    document.getElementById("sl-eq").addEventListener("input", (e) => {
      overrides.eq = parseFloat(e.target.value);
      document.getElementById("val-eq").textContent = `${overrides.eq.toFixed(0)}%`;
      renderAll();
    });

    document.getElementById("reset-stress").addEventListener("click", () => {
      overrides.roe = null;
      overrides.lag = null;
      overrides.capex = null;
      overrides.eq = null;
      renderAll();
    });

    document.getElementById("brief-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const code = document.getElementById("brief-code").value.trim();
      const msg = document.getElementById("brief-status-msg");
      const out = document.getElementById("brief-output");
      if (!code) return;

      msg.textContent = "Generating credit brief...";
      out.classList.add("hidden");
      try {
        const res = await fetch("/api/brief", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            archetype_id: activeId,
            regime: activeRegime,
            access_code: code,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          msg.textContent = data.detail || "Unable to generate brief.";
          return;
        }
        out.textContent = data.brief;
        out.classList.remove("hidden");
        const rem = data.quota ? data.quota.user_remaining : 0;
        msg.textContent = `Brief generated (${rem} remaining for this visitor).`;
      } catch (_err) {
        msg.textContent =
          "Live brief generation requires the local API service. Static snapshot mode displays all quantitative projections and tables.";
      }
    });
  }

  async function init() {
    wireControls();
    try {
      const resp = await fetch("data/universe.json");
      if (!resp.ok) throw new Error("Static snapshot missing");
      universe = await resp.json();
    } catch (_e) {
      const resp = await fetch("/api/universe");
      universe = await resp.json();
    }
    renderAll();
  }

  init();
})();
