/* Static, dependency-free web app for the N-channel JFET analyzer.
 *
 * Same equations and UI as the Python-backed page (src/web_app.py), but every
 * calculation and the transfer-curve SVG are produced in the browser, so the
 * site works by simply opening index.html or publishing it on GitHub Pages.
 */
(function () {
  "use strict";

  var DEFAULTS = {
    idss: "8",
    vp: "-4",
    vgs_min: "-4",
    vgs_max: "0",
    steps: "9",
    vdd: "15",
    rd: "2",
    rs: "1"
  };
  var FIELD_KEYS = ["idss", "vp", "vgs_min", "vgs_max", "steps", "vdd", "rd", "rs"];
  var UNIT_DEPENDENT = { idss: "current", rd: "resistance", rs: "resistance" };
  var CURRENT_SYMBOL = { ma: "mA", si: "A" };
  var RESISTANCE_SYMBOL = { ma: "kΩ", si: "Ω" };

  var currentUnits = "ma";

  function $(id) {
    return document.getElementById(id);
  }

  function esc(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  /* Compact number formatting similar to Python's :g (used in hints/errors). */
  function formatG(n) {
    if (!Number.isFinite(n)) return String(n);
    if (n === 0) return "0";
    var abs = Math.abs(n);
    if (abs >= 1e-4 && abs < 1e9) {
      return String(Number(n.toPrecision(10)));
    }
    return n.toExponential(8).replace(/\.?0+e/, "e").replace("e+", "e");
  }

  function currentLabel(units) {
    return units === "si" ? "ID (A)" : "ID (mA)";
  }

  function fmtCurrent(value, units) {
    return units === "si" ? value.toFixed(6) + " A" : value.toFixed(3) + " mA";
  }

  function unitLabels(units) {
    return {
      idss: CURRENT_SYMBOL[units],
      vp: "V",
      vgs_min: "V",
      vgs_max: "V",
      steps: "pts",
      vdd: "V",
      rd: RESISTANCE_SYMBOL[units],
      rs: RESISTANCE_SYMBOL[units]
    };
  }

  /* ---------------------------------------------------------------------
   * Unit conversion (mirrors src/app_core.py convert_input_values)
   * ------------------------------------------------------------------- */

  function convertValues(values, fromUnits, toUnits) {
    var out = {};
    FIELD_KEYS.forEach(function (key) {
      out[key] = String(values[key] === undefined || values[key] === null ? "" : values[key]).trim();
    });
    if (
      fromUnits === toUnits ||
      !CURRENT_SYMBOL[fromUnits] ||
      !CURRENT_SYMBOL[toUnits]
    ) {
      return out;
    }
    var toSi = fromUnits === "ma" && toUnits === "si";
    var scale = toSi
      ? { idss: 0.001, rd: 1000, rs: 1000 }
      : { idss: 1000, rd: 0.001, rs: 0.001 };
    Object.keys(UNIT_DEPENDENT).forEach(function (key) {
      if (out[key] === "") return;
      var number = Number(out[key]);
      if (!Number.isFinite(number)) return; // keep invalid text so validation reports it
      out[key] = formatG(number * scale[key]);
    });
    return out;
  }

  /* ---------------------------------------------------------------------
   * Engineering calculations (mirror src/jfet_model.py + src/self_bias.py)
   * Internal units: mA, kOhm, V.
   * ------------------------------------------------------------------- */

  function transferCurrent(idss, vp, vgs) {
    if (vgs > 0) {
      throw new Error("VGS > 0 is outside Lab 5 scope (forward gate bias not supported)");
    }
    if (vgs <= vp) return 0;
    return idss * Math.pow(1 - vgs / vp, 2);
  }

  function transferCurve(idss, vp, vgsMin, vgsMax, steps) {
    if (steps < 1) throw new Error("Steps must be >= 1");
    var lo = Math.max(vgsMin, vp);
    var hi = Math.min(vgsMax, 0);
    if (lo > hi) {
      throw new Error(
        "VGS range [" + formatG(vgsMin) + ", " + formatG(vgsMax) + "] has no overlap with [VP, 0] = [" +
          formatG(vp) + ", 0]"
      );
    }
    var vgsValues = [];
    if (steps === 1) {
      vgsValues.push(lo);
    } else {
      var step = (hi - lo) / (steps - 1);
      for (var i = 0; i < steps; i++) vgsValues.push(lo + i * step);
      vgsValues[vgsValues.length - 1] = hi; // exact endpoint (avoid floating drift)
    }
    return vgsValues.map(function (vgs) {
      return [vgs, transferCurrent(idss, vp, vgs)];
    });
  }

  function shockleyForVgs(idss, vp, vgs) {
    if (vgs <= vp) return 0;
    if (vgs > 0) vgs = 0;
    return idss * Math.pow(1 - vgs / vp, 2);
  }

  function solveQPoint(vdd, rd, rs, idss, vp) {
    if (rs === 0) return [idss, 0];

    var idUpper = Math.min(idss, Math.abs(vp) / rs);
    var g = function (id) {
      return shockleyForVgs(idss, vp, -id * rs) - id;
    };
    var gLo = g(0);
    var gHi = g(idUpper);

    if (Math.abs(gLo) < 1e-12) return [0, 0];
    if (Math.abs(gHi) < 1e-12) return [idUpper, -idUpper * rs];

    var lo = 0;
    var hi = idUpper;
    var glo = gLo;
    var ghi = gHi;

    if (glo * ghi > 0) {
      var found = false;
      var prevId = 0;
      var prevG = gLo;
      var nScan = 200;
      for (var i = 1; i <= nScan; i++) {
        var curId = (idUpper * i) / nScan;
        var curG = g(curId);
        if (Math.abs(curG) < 1e-12) return [curId, -curId * rs];
        if (prevG * curG <= 0) {
          lo = prevId;
          hi = curId;
          glo = prevG;
          ghi = curG;
          found = true;
          break;
        }
        prevId = curId;
        prevG = curG;
      }
      if (!found) {
        throw new Error(
          "No physical self-bias root found in VP <= VGS <= 0 (ID range [0, " +
            formatG(idUpper) + "] mA)."
        );
      }
    }

    for (var it = 0; it < 120; it++) {
      var mid = (lo + hi) / 2;
      var gmid = g(mid);
      if (Math.abs(gmid) < 1e-10 || hi - lo < 1e-10) {
        var vgsqMid = -mid * rs;
        if (vgsqMid < vp) vgsqMid = vp;
        if (vgsqMid > 0) vgsqMid = 0;
        return [mid, vgsqMid];
      }
      if (glo * gmid <= 0) {
        hi = mid;
        ghi = gmid;
      } else {
        lo = mid;
        glo = gmid;
      }
    }
    var lastMid = (lo + hi) / 2;
    var vgsq = -lastMid * rs;
    if (vgsq < vp) vgsq = vp;
    if (vgsq > 0) vgsq = 0;
    return [lastMid, vgsq];
  }

  function checkOperatingRegion(idq, vgsq, vdd, rd, rs, vp) {
    var vdsq = vdd - idq * (rd + rs);
    var limit = vgsq - vp;
    if (vdsq >= limit) {
      return { vdsq: vdsq, status: "VALID", message: "" };
    }
    return {
      vdsq: vdsq,
      status: "WARNING",
      message:
        "Q-point is outside saturation: VDSQ = " + vdsq.toFixed(3) +
        " V < VGS - VP = " + limit.toFixed(3) +
        " V. Shockley-model result is not reliable in this region."
    };
  }

  function toInternal(value, kind, units) {
    if (units !== "si") return value;
    if (kind === "current") return value * 1000;
    if (kind === "resistance") return value / 1000;
    return value;
  }

  function toDisplay(value, kind, units) {
    if (units !== "si") return value;
    if (kind === "current") return value / 1000;
    if (kind === "resistance") return value * 1000;
    return value;
  }

  /* Mirror src/web_app.py analyze_values() */
  function analyzeValues(values, units) {
    units = String(units || "ma").trim().toLowerCase() === "si" ? "si" : "ma";
    var clean = {};
    FIELD_KEYS.forEach(function (key) {
      clean[key] = String(values[key] === undefined || values[key] === null ? "" : values[key]).trim();
    });

    var errors = [];
    var parsed = {};

    [["idss", "IDSS"], ["vp", "VP"], ["vdd", "VDD"], ["rd", "RD"], ["rs", "RS"]].forEach(function (pair) {
      var key = pair[0];
      var label = pair[1];
      var raw = clean[key];
      if (raw === "") {
        errors.push(label + " is required");
        return;
      }
      // Python's float() accepts "nan" / "inf" spellings; treat them as
      // numeric but non-finite so the message matches the Python app.
      if (/^[+-]?(nan|inf(inity)?)$/i.test(raw)) {
        errors.push(label + " must be a finite number (got '" + raw + "')");
        return;
      }
      var number = Number(raw);
      if (Number.isNaN(number)) {
        errors.push(label + " must be a number (got '" + raw + "')");
        return;
      }
      if (!Number.isFinite(number)) {
        errors.push(label + " must be a finite number (got '" + raw + "')");
        return;
      }
      parsed[key] = number;
    });

    if (clean.vgs_min === "") {
      parsed.vgs_min = null;
    } else {
      var nMin = Number(clean.vgs_min);
      if (!Number.isFinite(nMin)) {
        errors.push("VGS min must be a finite number or blank (got '" + clean.vgs_min + "')");
      } else {
        parsed.vgs_min = nMin;
      }
    }

    if (clean.vgs_max === "") {
      errors.push("VGS max is required");
    } else {
      var nMax = Number(clean.vgs_max);
      if (!Number.isFinite(nMax)) {
        errors.push("VGS max must be a finite number (got '" + clean.vgs_max + "')");
      } else {
        parsed.vgs_max = nMax;
      }
    }

    var steps = null;
    if (clean.steps === "") {
      errors.push("Steps is required");
    } else if (!/^[+-]?\d+$/.test(clean.steps)) {
      errors.push("Steps must be an integer (got '" + clean.steps + "')");
    } else {
      steps = parseInt(clean.steps, 10);
      if (steps > 2001) errors.push("Steps must be <= 2001");
    }

    var result = null;
    if (errors.length === 0) {
      try {
        var idssI = toInternal(parsed.idss, "current", units);
        var rdI = toInternal(parsed.rd, "resistance", units);
        var rsI = toInternal(parsed.rs, "resistance", units);
        var vp = parsed.vp;
        var vdd = parsed.vdd;

        var validation = [];
        if (idssI <= 0) validation.push("IDSS must be > 0");
        if (vp >= 0) validation.push("VP must be < 0 (N-channel JFET)");
        if (rdI < 0) validation.push("RD must be >= 0");
        if (rsI < 0) validation.push("RS must be >= 0");
        if (validation.length) throw new Error(validation.join("; "));
        if (steps < 1) throw new Error("Steps must be >= 1");

        var loReq = parsed.vgs_min === null ? vp : parsed.vgs_min;
        var hiReq = parsed.vgs_max;
        var lo = Math.max(loReq, vp);
        var hi = Math.min(hiReq, 0);
        if (lo > hi) {
          throw new Error(
            "VGS range [" + formatG(loReq) + ", " + formatG(hiReq) + "] has no overlap with [VP, 0] = [" +
              formatG(vp) + ", 0]"
          );
        }
        var clamped = lo !== loReq || hi !== hiReq;
        var note = clamped
          ? "NOTE: VGS range clamped to [" + formatG(lo) + ", " + formatG(hi) + "] V (valid range is [VP, 0])"
          : "";

        var curveInternal = transferCurve(idssI, vp, lo, hi, steps);
        var curve = curveInternal.map(function (point) {
          return [point[0], toDisplay(point[1], "current", units)];
        });

        var qPoint = solveQPoint(vdd, rdI, rsI, idssI, vp);
        var idqI = qPoint[0];
        var vgsq = qPoint[1];
        var region = checkOperatingRegion(idqI, vgsq, vdd, rdI, rsI, vp);

        result = {
          units: units,
          curve: curve,
          current_label: currentLabel(units),
          current_unit: units === "si" ? "A" : "mA",
          resistance_unit: units === "si" ? "Ohm" : "kOhm",
          idq: idqI,
          idq_display: toDisplay(idqI, "current", units),
          vgsq: vgsq,
          vdsq: region.vdsq,
          status: region.status,
          message: region.message,
          idss: parsed.idss,
          vp: vp,
          vdd: vdd,
          rd: parsed.rd,
          rs: parsed.rs,
          lo: lo,
          hi: hi,
          steps: steps,
          clamped: clamped,
          note: note
        };
      } catch (exc) {
        errors = String(exc && exc.message ? exc.message : exc)
          .split("; ")
          .map(function (part) { return part.trim(); })
          .filter(Boolean);
        if (!errors.length) errors = [String(exc)];
      }
    }

    return { units: units, values: clean, errors: errors, result: result };
  }

  /* ---------------------------------------------------------------------
   * Chart (inline SVG; mirrors the matplotlib look of the Python page)
   * ------------------------------------------------------------------- */

  function niceTicks(min, max, target) {
    var range = max - min;
    if (!(range > 0)) return [min];
    var rawStep = range / Math.max(target, 1);
    var mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
    var norm = rawStep / mag;
    var mult;
    if (norm <= 1) mult = 1;
    else if (norm <= 2) mult = 2;
    else if (norm <= 2.5) mult = 2.5;
    else if (norm <= 5) mult = 5;
    else mult = 10;
    var step = mult * mag;
    var start = Math.ceil((min - 1e-12) / step) * step;
    var out = [];
    for (var v = start; v <= max + 1e-9; v += step) {
      out.push(Math.abs(v) < 1e-12 ? 0 : Number(v.toPrecision(12)));
    }
    return out;
  }

  function fmtTick(value, step) {
    if (step >= 1) return formatG(value);
    // Pick the decimal places needed to show the tick step exactly
    // (e.g. step 0.5 -> 1 dp, 0.25 -> 2 dp, 0.002 -> 3 dp).
    var decimals = 0;
    while (
      decimals < 6 &&
      Math.abs(step * Math.pow(10, decimals) - Math.round(step * Math.pow(10, decimals))) > 1e-6
    ) {
      decimals++;
    }
    return Number(value).toFixed(decimals);
  }

  function buildChartSVG(r) {
    var units = r.units;
    var vgsVals = r.curve.map(function (p) { return p[0]; });
    var idVals = r.curve.map(function (p) { return p[1]; });
    var idq = r.idq_display;
    var vgsq = r.vgsq;

    var W = 660;
    var H = 405;
    var m = { l: 64, r: 26, t: 48, b: 56 };
    var x0 = m.l;
    var x1 = W - m.r;
    var y0 = m.t;
    var y1 = H - m.b;

    var rawXMin = Math.min.apply(null, vgsVals.concat([0]));
    var rawXMax = Math.max.apply(null, vgsVals.concat([0]));
    var xSpan = Math.max(rawXMax - rawXMin, 1e-9);
    var xmin = rawXMin - 0.06 * xSpan;
    var xmax = rawXMax + 0.06 * xSpan;
    var yTop = Math.max.apply(null, idVals.concat([idq]));
    if (yTop <= 0) yTop = 1;
    var ymin = 0;
    var ymax = yTop * 1.16;

    function sx(v) { return x0 + ((v - xmin) / (xmax - xmin)) * (x1 - x0); }
    function sy(v) { return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0); }

    var xTicks = niceTicks(xmin, xmax, 9);
    var yTicks = niceTicks(ymin, ymax, 6);
    var xStep = xTicks.length > 1 ? xTicks[1] - xTicks[0] : 1;
    var yStep = yTicks.length > 1 ? yTicks[1] - yTicks[0] : 1;

    var parts = [];
    parts.push(
      '<svg class="chart" viewBox="0 0 ' + W + " " + H + '" role="img" ' +
        'aria-label="Transfer characteristic: ID (' + esc(r.current_unit) +
        ') versus VGS (V) with the self-bias Q-point marked" ' +
        'xmlns="http://www.w3.org/2000/svg">'
    );
    parts.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#ffffff"/>');

    // Grid
    xTicks.forEach(function (t) {
      parts.push(
        '<line x1="' + sx(t).toFixed(2) + '" y1="' + y0 + '" x2="' + sx(t).toFixed(2) +
          '" y2="' + y1 + '" stroke="#c9d9e8" stroke-width="1" stroke-dasharray="4 4"/>'
      );
    });
    yTicks.forEach(function (t) {
      parts.push(
        '<line x1="' + x0 + '" y1="' + sy(t).toFixed(2) + '" x2="' + x1 +
          '" y2="' + sy(t).toFixed(2) + '" stroke="#c9d9e8" stroke-width="1" stroke-dasharray="4 4"/>'
      );
    });

    // Axes through VGS = 0 and ID = 0
    parts.push('<line x1="' + x0 + '" y1="' + sy(0).toFixed(2) + '" x2="' + x1 + '" y2="' + sy(0).toFixed(2) +
      '" stroke="#33475b" stroke-width="1.2"/>');
    if (xmin <= 0 && 0 <= xmax) {
      parts.push('<line x1="' + sx(0).toFixed(2) + '" y1="' + y0 + '" x2="' + sx(0).toFixed(2) + '" y2="' + y1 +
        '" stroke="#33475b" stroke-width="1.2"/>');
    }

    // Plot area clip (curve, markers, drop lines, Q-point)
    parts.push('<clipPath id="jfet-plot-clip"><rect x="' + x0 + '" y="' + y0 + '" width="' + (x1 - x0) +
      '" height="' + (y1 - y0) + '"/></clipPath>');
    parts.push('<g clip-path="url(#jfet-plot-clip)">');

    var qx = sx(vgsq);
    var qy = sy(idq);
    parts.push('<line x1="' + qx.toFixed(2) + '" y1="' + sy(0).toFixed(2) + '" x2="' + qx.toFixed(2) + '" y2="' +
      qy.toFixed(2) + '" stroke="#d35400" stroke-width="1.4" stroke-dasharray="5 4" opacity="0.8"/>');
    parts.push('<line x1="' + x0 + '" y1="' + qy.toFixed(2) + '" x2="' + qx.toFixed(2) + '" y2="' + qy.toFixed(2) +
      '" stroke="#d35400" stroke-width="1.4" stroke-dasharray="5 4" opacity="0.8"/>');

    var path = r.curve.map(function (p, i) {
      return (i === 0 ? "M" : "L") + sx(p[0]).toFixed(2) + "," + sy(p[1]).toFixed(2);
    }).join(" ");
    parts.push('<path d="' + path + '" fill="none" stroke="#1d638b" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>');

    r.curve.forEach(function (p) {
      parts.push('<circle cx="' + sx(p[0]).toFixed(2) + '" cy="' + sy(p[1]).toFixed(2) +
        '" r="4" fill="#1d638b"/>');
    });

    parts.push('<rect x="' + (qx - 4.5).toFixed(2) + '" y="' + (qy - 4.5).toFixed(2) +
      '" width="9" height="9" fill="#d35400" stroke="#8a3600" stroke-width="1"/>');
    parts.push("</g>");

    // Title
    parts.push('<text x="' + ((x0 + x1) / 2) + '" y="28" text-anchor="middle" font-size="15" fill="#103658">N-channel JFET Transfer Characteristic</text>');

    // Tick labels
    xTicks.forEach(function (t) {
      parts.push('<text x="' + sx(t).toFixed(2) + '" y="' + (y1 + 19) + '" text-anchor="middle" font-size="11.5" fill="#33475b">' +
        esc(fmtTick(t, xStep)) + "</text>");
    });
    yTicks.forEach(function (t) {
      parts.push('<text x="' + (x0 - 9) + '" y="' + (sy(t) + 4).toFixed(2) + '" text-anchor="end" font-size="11.5" fill="#33475b">' +
        esc(fmtTick(t, yStep)) + "</text>");
    });

    // Axis labels
    parts.push('<text x="' + ((x0 + x1) / 2) + '" y="' + (H - 14) + '" text-anchor="middle" font-size="13" fill="#17344b">VGS (V)</text>');
    parts.push('<text x="18" y="' + ((y0 + y1) / 2) + '" text-anchor="middle" font-size="13" fill="#17344b" transform="rotate(-90 18 ' +
      ((y0 + y1) / 2) + ')">' + esc(r.current_label) + "</text>");

    // Legend (top-left inside plot)
    var curveLabel = "Transfer curve (Shockley)";
    var qLabel = "Q-point (VGSQ = " + vgsq.toFixed(3) + " V, IDQ = " + fmtCurrent(idq, units) + ")";
    var legendW = Math.max(curveLabel.length, qLabel.length) * 6.2 + 48;
    var lx = x0 + 12;
    var ly = y0 + 10;
    parts.push('<rect x="' + lx + '" y="' + ly + '" width="' + legendW.toFixed(0) + '" height="44" rx="3" fill="#ffffff" fill-opacity="0.93" stroke="#d3e0ec"/>');
    parts.push('<line x1="' + (lx + 10) + '" y1="' + (ly + 14) + '" x2="' + (lx + 30) + '" y2="' + (ly + 14) + '" stroke="#1d638b" stroke-width="2.4"/>');
    parts.push('<circle cx="' + (lx + 20) + '" cy="' + (ly + 14) + '" r="3.6" fill="#1d638b"/>');
    parts.push('<text x="' + (lx + 37) + '" y="' + (ly + 18) + '" font-size="11" fill="#17344b">' + esc(curveLabel) + "</text>");
    parts.push('<rect x="' + (lx + 16) + '" y="' + (ly + 27) + '" width="8" height="8" fill="#d35400" stroke="#8a3600" stroke-width="0.8"/>');
    parts.push('<text x="' + (lx + 37) + '" y="' + (ly + 36) + '" font-size="11" fill="#17344b">' + esc(qLabel) + "</text>");

    parts.push("</svg>");
    return parts.join("");
  }

  /* ---------------------------------------------------------------------
   * DOM rendering
   * ------------------------------------------------------------------- */

  function updateUnitTabs() {
    document.querySelectorAll(".mode-tab[data-units]").forEach(function (btn) {
      var active = btn.dataset.units === currentUnits;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function updateUnitLabels() {
    var labels = unitLabels(currentUnits);
    document.querySelectorAll("[data-unit-for]").forEach(function (el) {
      el.textContent = labels[el.dataset.unitFor] || "";
    });
  }

  function renderResults(result, units) {
    var rows;
    if (!result) {
      rows = [
        ["IDQ", "—"],
        ["VGSQ", "—"],
        ["VDSQ", "—"],
        ["STATUS", '<span class="badge">—</span>']
      ];
    } else {
      var badge = result.status === "VALID"
        ? '<span class="badge badge-ok">VALID</span>'
        : '<span class="badge badge-warn">WARNING</span>';
      rows = [
        ["IDQ", esc(fmtCurrent(result.idq_display, units))],
        ["VGSQ", esc(result.vgsq.toFixed(3) + " V")],
        ["VDSQ", esc(result.vdsq.toFixed(3) + " V")],
        ["STATUS", badge]
      ];
    }
    $("results-body").innerHTML = rows.map(function (row) {
      return '<tr><th scope="row">' + row[0] + '</th><td class="value">' + row[1] + "</td></tr>";
    }).join("");
  }

  function renderStatus(result) {
    if (!result) return "";
    if (result.status === "VALID") {
      var limit = result.vgsq - result.vp;
      return (
        '<div class="banner banner-active" role="status">' +
        "<strong>STATUS: VALID — Saturation OK</strong>" +
        "<span>VDSQ = " + result.vdsq.toFixed(3) + " V ≥ VGSQ − VP = " + limit.toFixed(3) +
        " V. The Q-point is in the saturation region, so the Shockley model applies.</span>" +
        "</div>"
      );
    }
    return (
      '<div class="banner banner-warning" role="status">' +
      "<strong>STATUS: WARNING — Outside saturation</strong>" +
      "<span>" + esc(result.message) + "</span>" +
      "</div>"
    );
  }

  function renderDetails(r, units) {
    if (!r) return "";
    var valid = r.status === "VALID";
    var limit = r.vgsq - r.vp;
    var idqStr = fmtCurrent(r.idq_display, units);
    var resUnit = RESISTANCE_SYMBOL[units];
    var curUnit = CURRENT_SYMBOL[units];

    var rows = [
      ["Shockley: ID = IDSS (1 − VGS / VP)²", "IDSS = " + formatG(r.idss) + " " + curUnit + ", VP = " + formatG(r.vp) + " V"],
      ["Self-bias line: VGS = −ID · RS", "RS = " + formatG(r.rs) + " " + resUnit],
      ["Q-point root in VP ≤ VGS ≤ 0", "VGSQ = " + r.vgsq.toFixed(3) + " V, IDQ = " + idqStr],
      ["VDSQ = VDD − IDQ (RD + RS)",
        formatG(r.vdd) + " V − " + idqStr + " × (" + formatG(r.rd) + " + " + formatG(r.rs) + ") " + resUnit +
        " = " + r.vdsq.toFixed(3) + " V"],
      ["Saturation check: VDSQ ≥ VGSQ − VP",
        r.vdsq.toFixed(3) + " V ≥ " + limit.toFixed(3) + " V → " + (valid ? "PASS" : "FAIL (WARNING)")],
      ["Transfer curve range", "VGS ∈ [" + formatG(r.lo) + ", " + formatG(r.hi) + "] V, " + r.steps + " points"]
    ];
    var interRows = rows.map(function (row) {
      return '<tr><th scope="row">' + esc(row[0]) + "</th><td>" + esc(row[1]) + "</td></tr>";
    }).join("");

    var pointRows = r.curve.map(function (point) {
      var drain = units === "si" ? point[1].toFixed(6) : point[1].toFixed(3);
      return "<tr><td>" + point[0].toFixed(3) + "</td><td>" + drain + "</td></tr>";
    }).join("");

    var note = r.clamped && r.note
      ? '<p class="hint note-inline">' + esc(r.note) + "</p>"
      : "";
    var points = '<p class="subhead">Transfer points</p>' +
      '<table class="compare"><thead><tr><th scope="col" style="text-align:left">VGS (V)</th>' +
      '<th scope="col">' + esc(r.current_label) + "</th></tr></thead><tbody>" + pointRows + "</tbody></table>";

    return '<details class="details"><summary>Calculation details</summary>' + note +
      '<table class="intermediate"><tbody>' + interRows + "</tbody></table>" + points + "</details>";
  }

  function renderAll(state) {
    var units = state.units;
    var values = state.values;
    var errors = state.errors;
    var result = state.result;

    // Error banner
    $("error-slot").innerHTML = errors.length
      ? '<div class="banner banner-error" role="alert"><strong>Invalid input — please fix the following:</strong><ul>' +
        errors.map(function (e) { return "<li>" + esc(e) + "</li>"; }).join("") +
        "</ul></div>"
      : "";

    updateUnitTabs();
    updateUnitLabels();

    $("mode-label").textContent =
      CURRENT_SYMBOL[units] + " / " + RESISTANCE_SYMBOL[units] + " / V — Shockley + self-bias";

    // Chart
    if (result) {
      $("chart-slot").innerHTML = buildChartSVG(result);
      var hint = "Transfer curve: " + result.steps + " points over VGS ∈ [" + formatG(result.lo) +
        ", " + formatG(result.hi) + "] V. The orange square marks the self-bias Q-point on the same curve.";
      if (result.clamped && result.note) {
        hint += ' <span class="note-inline">' + esc(result.note) + "</span>";
      }
      $("chart-hint").innerHTML = hint;
    } else {
      $("chart-slot").innerHTML =
        '<div class="placeholder"><p>No plot — fix the input errors above and run the analysis again.</p></div>';
      $("chart-hint").textContent = "The transfer curve appears here after a successful analysis.";
    }

    renderResults(result, units);
    $("status-slot").innerHTML = renderStatus(result);
    $("details-slot").innerHTML = renderDetails(result, units);

    // Self-bias circuit labels show the values currently entered
    $("c-vdd").textContent = "VDD = " + (values.vdd || "—") + " V";
    $("c-rd").textContent = (values.rd || "—") + " " + RESISTANCE_SYMBOL[units];
    $("c-rs").textContent = (values.rs || "—") + " " + RESISTANCE_SYMBOL[units];
  }

  /* ---------------------------------------------------------------------
   * Wiring
   * ------------------------------------------------------------------- */

  function readRawValues() {
    var values = {};
    FIELD_KEYS.forEach(function (key) {
      values[key] = $(key).value;
    });
    return values;
  }

  function runFromForm() {
    renderAll(analyzeValues(readRawValues(), currentUnits));
  }

  function init() {
    FIELD_KEYS.forEach(function (key) {
      $(key).value = DEFAULTS[key];
    });
    currentUnits = "ma";
    updateUnitTabs();
    updateUnitLabels();
    runFromForm();

    $("analyze-form").addEventListener("submit", function (event) {
      event.preventDefault();
      runFromForm();
    });

    document.querySelectorAll(".mode-tab[data-units]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = btn.dataset.units;
        if (target === currentUnits) {
          runFromForm();
          return;
        }
        var converted = convertValues(readRawValues(), currentUnits, target);
        FIELD_KEYS.forEach(function (key) {
          $(key).value = converted[key];
        });
        currentUnits = target;
        updateUnitTabs();
        updateUnitLabels();
        runFromForm();
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  // Exposed for automated checks (not used by the UI).
  window.JfetApp = {
    analyzeValues: analyzeValues,
    convertValues: convertValues,
    DEFAULTS: DEFAULTS
  };
})();
