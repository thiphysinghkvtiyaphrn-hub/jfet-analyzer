/* Lab 06 — FET Bias & Q-Point Analyzer (static, dependency-free web app).
 *
 * Mirrors src/fet_lab06.py: same devices, bias methods, validation, equations
 * and status names. Internal units: mA, kOhm, V, mA/V^2. Works from file://
 * because all calculations and SVG drawing happen locally in the browser.
 */
(function () {
  "use strict";

  var DEVICE_LABELS = {
    jfet: "N-channel JFET",
    dmosfet: "N-channel d-MOSFET",
    emosfet: "N-channel e-MOSFET"
  };
  var BIAS_LABELS = {
    fixed: "Fixed Bias",
    self: "Self-Bias",
    divider: "Voltage-Divider Bias",
    feedback: "Drain-to-Gate Feedback Bias"
  };
  var SHORT_DEVICE = { jfet: "JFET", dmosfet: "d-MOSFET", emosfet: "e-MOSFET" };
  var SHORT_BIAS = { fixed: "Fixed", self: "Self-Bias", divider: "Divider", feedback: "Feedback" };
  var SUPPORTED_BIASES = {
    jfet: ["fixed", "self", "divider"],
    dmosfet: ["fixed", "self", "divider"],
    emosfet: ["fixed", "divider", "feedback"]
  };
  var PAIRS = {
    "jfet|fixed": "EE01", "jfet|self": "EE02", "jfet|divider": "EE03",
    "dmosfet|fixed": "EE04", "dmosfet|self": "EE05", "dmosfet|divider": "EE06",
    "emosfet|fixed": "EE07", "emosfet|divider": "EE08", "emosfet|feedback": "EE09"
  };
  var CASE_ORDER = ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"];
  var FIELD_LABELS = {
    idss: "IDSS", vp: "VP", vt: "VT", k: "K",
    vdd: "VDD", vg: "VG", rd: "RD", rs: "RS", r1: "R1", r2: "R2"
  };
  var FIELD_ORDER = ["idss", "vp", "vt", "k", "vdd", "vg", "rd", "rs", "r1", "r2"];
  var UNIT_DEPENDENT = {
    idss: "current", k: "conductance", rd: "resistance",
    rs: "resistance", r1: "resistance", r2: "resistance"
  };
  var BASELINE_VALUES = {
    idss: "8", vp: "-4", vt: "2", k: "1", vdd: "15",
    vg: "0", rd: "2", rs: "1", r1: "400", r2: "100"
  };

  function presetValues(overrides) {
    var values = {}, key;
    for (key in BASELINE_VALUES) values[key] = BASELINE_VALUES[key];
    for (key in overrides) values[key] = overrides[key];
    return values;
  }

  var PRESETS = {
    EE01: { device: "jfet", bias: "fixed", values: presetValues({ vdd: "15", rd: "2", rs: "0", vg: "-2" }) },
    EE02: { device: "jfet", bias: "self", values: presetValues({ vdd: "15", rd: "2", rs: "1" }) },
    EE03: { device: "jfet", bias: "divider", values: presetValues({ vdd: "15", rd: "1", rs: "1", r1: "400", r2: "100" }) },
    EE04: { device: "dmosfet", bias: "fixed", values: presetValues({ vdd: "15", rd: "0.5", rs: "0", vg: "1" }) },
    EE05: { device: "dmosfet", bias: "self", values: presetValues({ vdd: "15", rd: "2", rs: "1" }) },
    EE06: { device: "dmosfet", bias: "divider", values: presetValues({ vdd: "15", rd: "0.5", rs: "0.2", r1: "400", r2: "100" }) },
    EE07: { device: "emosfet", bias: "fixed", values: presetValues({ vdd: "15", rd: "2", rs: "0", vg: "4", vt: "2", k: "1" }) },
    EE08: { device: "emosfet", bias: "divider", values: presetValues({ vdd: "15", rd: "2", rs: "0.5", vt: "2", k: "0.5", r1: "200", r2: "100" }) },
    EE09: { device: "emosfet", bias: "feedback", values: presetValues({ vdd: "12", rd: "2", rs: "0", vt: "2", k: "1" }) }
  };

  var NUMBER_RE = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
  var NONFINITE_RE = /^[+-]?(?:nan|inf(?:inity)?)$/i;
  var currentUnits = "ma";
  var currentDevice = "jfet";
  var currentBias = "self";

  function $(id) { return document.getElementById(id); }

  function esc(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function cleanZero(n) { return Math.abs(n) < 1e-12 ? 0 : n; }

  function formatG(n) {
    if (!Number.isFinite(n)) return String(n);
    if (n === 0) return "0";
    var abs = Math.abs(n);
    if (abs >= 1e-4 && abs < 1e9) return String(Number(n.toPrecision(10)));
    return n.toExponential(8).replace(/\.?0+e/, "e").replace("e+", "e");
  }

  function fixed(value, digits) {
    var threshold = 0.5 * Math.pow(10, -digits);
    if (Math.abs(value) < threshold) value = 0;
    return value.toFixed(digits);
  }

  function currentSymbol(units) { return units === "si" ? "A" : "mA"; }
  function resistanceSymbol(units) { return units === "si" ? "Ω" : "kΩ"; }
  function conductanceSymbol(units) { return units === "si" ? "A/V²" : "mA/V²"; }
  function currentAxisLabel(units) { return units === "si" ? "ID (A)" : "ID (mA)"; }

  function fmtCurrent(value, units) {
    return units === "si" ? fixed(value, 6) + " A" : fixed(value, 3) + " mA";
  }

  function unitLabels(units) {
    var r = resistanceSymbol(units), c = currentSymbol(units);
    return {
      idss: c, vp: "V", vt: "V", k: conductanceSymbol(units),
      vdd: "V", vg: "V", rd: r, rs: r, r1: r, r2: r
    };
  }

  function toInternal(value, kind, units) {
    if (units !== "si") return value;
    if (kind === "current" || kind === "conductance") return value * 1000;
    if (kind === "resistance") return value / 1000;
    return value;
  }

  function toDisplay(value, kind, units) {
    if (units !== "si") return value;
    if (kind === "current" || kind === "conductance") return value / 1000;
    if (kind === "resistance") return value * 1000;
    return value;
  }

  function convertValues(values, fromUnits, toUnits) {
    var out = {}, key;
    for (key in values) {
      out[key] = String(values[key] === undefined || values[key] === null ? "" : values[key]).trim();
    }
    if (fromUnits === toUnits || (fromUnits !== "ma" && fromUnits !== "si") ||
        (toUnits !== "ma" && toUnits !== "si")) return out;
    var toSi = fromUnits === "ma" && toUnits === "si";
    Object.keys(UNIT_DEPENDENT).forEach(function (k) {
      if (out[k] === undefined || out[k] === "") return;
      var raw = out[k];
      if (NONFINITE_RE.test(raw) || !NUMBER_RE.test(raw)) return;
      var n = Number(raw);
      if (!Number.isFinite(n)) return;
      var kind = UNIT_DEPENDENT[k], converted;
      if (kind === "resistance") converted = toSi ? n * 1000 : n / 1000;
      else converted = toSi ? n / 1000 : n * 1000;
      out[k] = formatG(converted);
    });
    return out;
  }

  /* ---------- Device model ---------- */
  function deviceCurrent(device, params, vgs) {
    vgs = Number(vgs);
    if (device === "jfet" || device === "dmosfet") {
      var idss = Number(params.idss), vp = Number(params.vp);
      if (vgs <= vp) return 0;
      return idss * Math.pow(1 - vgs / vp, 2);
    }
    if (device === "emosfet") {
      var vt = Number(params.vt), k = Number(params.k);
      if (vgs <= vt) return 0;
      return k * Math.pow(vgs - vt, 2);
    }
    throw new Error("Unknown device '" + device + "'");
  }

  function requiredFields(device, bias) {
    var needed = ["vdd", "rd"];
    if (device === "jfet" || device === "dmosfet") needed = ["idss", "vp"].concat(needed);
    else needed = ["vt", "k"].concat(needed);
    if (bias === "fixed") needed.push("vg");
    else if (bias === "self") needed.push("rs");
    else if (bias === "divider") needed = needed.concat(["r1", "r2", "rs"]);
    return FIELD_ORDER.filter(function (k) { return needed.indexOf(k) !== -1; });
  }

  function acceptedReason(device, thresholdName) {
    if (device === "jfet") return "Accepted: physical root in " + thresholdName + " < VGS ≤ 0";
    return "Accepted: physical conducting root with VGS > " + thresholdName;
  }

  function solveQPoint(device, bias, params) {
    var vdd = Number(params.vdd), rd = Number(params.rd), rs = Number(params.rs);
    var threshold = device === "emosfet" ? Number(params.vt) : Number(params.vp);
    var thresholdName = device === "emosfet" ? "VT" : "VP";
    var c, reff, vgNode = null;
    if (bias === "fixed") { c = Number(params.vg); reff = 0; }
    else if (bias === "self") { c = 0; reff = rs; }
    else if (bias === "divider") {
      vgNode = vdd * Number(params.r2) / (Number(params.r1) + Number(params.r2));
      c = vgNode; reff = rs;
    } else { c = vdd; reff = rd + rs; }

    var outParams = {
      vdd: vdd, rd: rd, rs: rs,
      r1: Number(params.r1 || 0), r2: Number(params.r2 || 0), vg: Number(params.vg || 0),
      idss: Number(params.idss || 0), vp: Number(params.vp || 0),
      vt: Number(params.vt || 0), k: Number(params.k || 0), vg_node: vgNode
    };

    function build(status, message, idq, vgsq, vdsq, vg, vs, vd, limit,
                   saturation, cutoff, outOfModel, quadratic) {
      return {
        device: device, bias: bias,
        device_label: DEVICE_LABELS[device], bias_label: BIAS_LABELS[bias],
        case: PAIRS[device + "|" + bias] || "Custom",
        status: status, message: message,
        idq: cleanZero(idq), vgsq: cleanZero(vgsq), vdsq: cleanZero(vdsq),
        vg: cleanZero(vg), vs: cleanZero(vs), vd: cleanZero(vd),
        limit: cleanZero(limit), threshold: threshold, threshold_name: thresholdName,
        saturation: saturation, cutoff: cutoff, out_of_model: outOfModel,
        bias_c: c, bias_reff: reff, params: outParams, quadratic: quadratic
      };
    }

    if (c <= threshold) {
      var cutoffMsg = "Cutoff: VGSQ = " + fixed(c, 3) + " V ≤ " + thresholdName + " = " +
        fixed(threshold, 3) + " V, so ID = 0 and the device is off. VDS = VDD = " + fixed(vdd, 3) + " V.";
      return build("CUTOFF", cutoffMsg, 0, c, vdd, c, 0, vdd, c - threshold,
                   null, true, false, { mode: "cutoff", a: null, b: null, c: null, roots: [] });
    }

    var roots = [], quadratic;
    if (reff === 0) {
      var idRaw = deviceCurrent(device, params, c), vgsR = c;
      var acc = true, reason = acceptedReason(device, thresholdName);
      if (device === "jfet" && vgsR > 1e-9) {
        acc = false; reason = "VGS > 0 V (outside N-JFET model: forward gate bias)";
      }
      roots.push({ id: idRaw, vgs: vgsR, accepted: acc, reason: reason });
      quadratic = { mode: "direct", a: null, b: null, c: null, roots: roots };
    } else {
      var qa, qb, qc;
      if (device === "jfet" || device === "dmosfet") {
        var aCoef = Number(params.idss) / Math.pow(Number(params.vp), 2);
        var bShift = Number(params.vp) - c;
        qa = aCoef * reff * reff;
        qb = 2 * aCoef * bShift * reff - 1;
        qc = aCoef * bShift * bShift;
      } else {
        var kVal = Number(params.k), bShiftE = c - Number(params.vt);
        qa = kVal * reff * reff;
        qb = -(2 * kVal * bShiftE * reff + 1);
        qc = kVal * bShiftE * bShiftE;
      }
      var disc = qb * qb - 4 * qa * qc;
      var scale = Math.max(1, Math.abs(qb * qb), Math.abs(4 * qa * qc));
      if (disc < 0 && Math.abs(disc) <= 1e-12 * scale) disc = 0;
      if (disc >= 0) {
        var rootDisc = Math.sqrt(disc);
        var rawIds = [(-qb - rootDisc) / (2 * qa), (-qb + rootDisc) / (2 * qa)];
        if (rawIds.length === 2 && Math.abs(rawIds[0] - rawIds[1]) <= 1e-9 * Math.max(1, Math.abs(rawIds[0]))) {
          rawIds = [rawIds[0]];
        }
        rawIds.forEach(function (rid) {
          var vgsR2 = c - reff * rid;
          var accepted = true, why = acceptedReason(device, thresholdName);
          if (rid < -1e-9) {
            accepted = false; why = "ID = " + fixed(rid, 3) + " mA < 0 (non-physical)";
          } else if (device === "jfet" && vgsR2 > 1e-9) {
            accepted = false; why = "VGS = " + fixed(vgsR2, 3) + " V > 0 V (outside N-JFET model: forward gate bias)";
          } else if (vgsR2 <= threshold + 1e-9) {
            accepted = false;
            if (device === "emosfet") {
              why = "VGS = " + fixed(vgsR2, 3) + " V ≤ " + thresholdName + " = " + fixed(threshold, 3) +
                " V (cutoff region — spurious quadratic root)";
            } else {
              why = "VGS = " + fixed(vgsR2, 3) + " V ≤ " + thresholdName + " = " + fixed(threshold, 3) +
                " V (cutoff region — outside the conducting range)";
            }
          }
          roots.push({ id: rid, vgs: vgsR2, accepted: accepted, reason: why });
        });
        roots.sort(function (a, b) { return a.id - b.id; });
      }
      quadratic = { mode: "quadratic", a: qa, b: qb, c: qc, roots: roots };
    }

    var acceptedRoots = roots.filter(function (rt) { return rt.accepted; });
    var chosen = acceptedRoots.length ? acceptedRoots[0] : null;
    var oomRoot = null;
    if (!chosen && device === "jfet") {
      for (var i = 0; i < roots.length; i++) {
        if (roots[i].id >= -1e-9 && roots[i].vgs > 1e-9) { oomRoot = roots[i]; break; }
      }
    }

    if (!chosen && !oomRoot) {
      return build("NO_ROOT",
        "No physical root: the device equation and bias relation do not intersect in the valid conducting region.",
        0, c, 0, c, 0, vdd, c - threshold, null, false, false, quadratic);
    }

    if (oomRoot) {
      var oid = oomRoot.id, ovgs = oomRoot.vgs;
      var ovs = oid * rs, ovd = vdd - oid * rd, ovds = ovd - ovs, ovg = ovs + ovgs;
      var oomMsg = "Outside model: VGSQ = " + (ovgs >= 0 ? "+" : "") + fixed(ovgs, 3) +
        " V > 0 V. The N-channel JFET Shockley model is limited to " + thresholdName +
        " ≤ VGS ≤ 0 (reverse-biased gate); forward gate bias is not covered, so this is not a verified Q-point.";
      return build("OUT_OF_MODEL", oomMsg, oid, ovgs, ovds, ovg, ovs, ovd, ovgs - threshold,
                   null, false, true, quadratic);
    }

    var idq = chosen.id;
    if (Math.abs(idq) < 1e-9) idq = 0;
    var vgsq = c - reff * idq;
    var vs = idq * rs, vd = vdd - idq * rd, vdsq = vd - vs, vg = vs + vgsq;
    var limit = vgsq - threshold;

    if (device === "jfet" && vgsq > 1e-9) {
      var oomMsg2 = "Outside model: VGSQ = " + (vgsq >= 0 ? "+" : "") + fixed(vgsq, 3) +
        " V > 0 V. The N-channel JFET Shockley model is limited to " + thresholdName +
        " ≤ VGS ≤ 0 (reverse-biased gate); forward gate bias is not covered, so this is not a verified Q-point.";
      return build("OUT_OF_MODEL", oomMsg2, idq, vgsq, vdsq, vg, vs, vd, limit,
                   null, false, true, quadratic);
    }
    if (vdsq + 1e-9 >= limit) {
      return build("VALID", "", idq, vgsq, vdsq, vg, vs, vd, limit, true, false, false, quadratic);
    }
    var warnMsg = "Operating region not verified: VDSQ = " + fixed(vdsq, 3) + " V < VGSQ − " +
      thresholdName + " = " + fixed(limit, 3) +
      " V. The Q-point is outside saturation (ohmic/triode region), so the saturation-region model does not apply.";
    return build("WARNING", warnMsg, idq, vgsq, vdsq, vg, vs, vd, limit, false, false, false, quadratic);
  }

  function analyzeValues(values, units) {
    units = String(units || "ma").trim().toLowerCase() === "si" ? "si" : "ma";
    var clean = {}, key;
    var keys = FIELD_ORDER.concat(["device", "bias"]);
    for (key in values) {
      if (keys.indexOf(key) === -1) clean[key] = String(values[key] === undefined || values[key] === null ? "" : values[key]).trim();
    }
    keys.forEach(function (k) {
      var raw = values[k];
      clean[k] = String(raw === undefined || raw === null ? "" : raw).trim();
    });
    clean.device = (clean.device || "").toLowerCase();
    clean.bias = (clean.bias || "").toLowerCase();
    var errors = [], device = clean.device, bias = clean.bias;
    if (!DEVICE_LABELS[device]) {
      errors.push("Unknown device '" + clean.device + "' (expected jfet, dmosfet or emosfet)");
    }
    if (!BIAS_LABELS[bias]) {
      errors.push("Unknown bias '" + clean.bias + "' (expected fixed, self, divider or feedback)");
    }
    if (errors.length) return { units: units, values: clean, errors: errors, result: null };
    if (SUPPORTED_BIASES[device].indexOf(bias) === -1) {
      errors.push("Bias '" + bias + "' is not supported for " + device + " (supported: " +
        SUPPORTED_BIASES[device].join(", ") + ")");
      return { units: units, values: clean, errors: errors, result: null };
    }

    var parsed = {};
    requiredFields(device, bias).forEach(function (k) {
      var raw = clean[k], label = FIELD_LABELS[k];
      if (raw === "") errors.push(label + " is required");
      else if (NONFINITE_RE.test(raw)) errors.push(label + " must be a finite number (got '" + raw + "')");
      else if (!NUMBER_RE.test(raw)) errors.push(label + " must be a number (got '" + raw + "')");
      else {
        var n = Number(raw);
        if (!Number.isFinite(n)) errors.push(label + " must be a finite number (got '" + raw + "')");
        else parsed[k] = n;
      }
    });
    if (errors.length) return { units: units, values: clean, errors: errors, result: null };

    var internal = {};
    Object.keys(parsed).forEach(function (k) {
      internal[k] = toInternal(parsed[k], UNIT_DEPENDENT[k] || "voltage", units);
    });
    if (internal.vdd <= 0) errors.push("VDD must be > 0");
    if (internal.rd < 0) errors.push("RD must be >= 0");
    if (device === "jfet" || device === "dmosfet") {
      if (internal.idss <= 0) errors.push("IDSS must be > 0");
      if (internal.vp >= 0) errors.push("VP must be < 0 (N-channel JFET/d-MOSFET)");
    } else {
      if (internal.vt <= 0) errors.push("VT must be > 0 (enhancement N-channel e-MOSFET)");
      if (internal.k <= 0) errors.push("K must be > 0");
    }
    if ((bias === "self" || bias === "divider") && internal.rs < 0) errors.push("RS must be >= 0");
    if (bias === "divider") {
      if (internal.r1 <= 0) errors.push("R1 must be > 0");
      if (internal.r2 <= 0) errors.push("R2 must be > 0");
    }
    if (errors.length) return { units: units, values: clean, errors: errors, result: null };

    var params = {
      vdd: internal.vdd, rd: internal.rd,
      rs: (bias === "self" || bias === "divider") ? internal.rs : 0,
      r1: internal.r1 || 0, r2: internal.r2 || 0, vg: internal.vg || 0,
      idss: internal.idss || 0, vp: internal.vp || 0, vt: internal.vt || 0, k: internal.k || 0
    };
    var result = solveQPoint(device, bias, params);
    result.units = units;
    result.idq_display = toDisplay(result.idq, "current", units);
    return { units: units, values: clean, errors: [], result: result };
  }

  /* ---------- Chart helpers (SVG) ---------- */
  function chartFrame() { return { W: 560, H: 390, x0: 64, y0: 52, x1: 536, y1: 332 }; }

  function niceStep(raw) {
    if (!(raw > 0) || !Number.isFinite(raw)) return 1;
    var exp = Math.floor(Math.log(raw) / Math.LN10);
    var frac = raw / Math.pow(10, exp), nice;
    if (frac <= 1) nice = 1;
    else if (frac <= 2) nice = 2;
    else if (frac <= 2.5) nice = 2.5;
    else if (frac <= 5) nice = 5;
    else nice = 10;
    return nice * Math.pow(10, exp);
  }

  function makeTicks(min, max, target) {
    var step = niceStep((max - min) / target), values = [];
    var start = Math.ceil(min / step - 1e-9) * step;
    for (var v = start; v <= max + step * 1e-7; v += step) {
      values.push(Math.abs(v) < step * 1e-9 ? 0 : v);
      if (values.length > 24) break;
    }
    return { values: values, step: step };
  }

  function decimalsForStep(step) {
    var d = 0;
    while (d < 6) {
      var scaled = step * Math.pow(10, d);
      if (Math.abs(scaled - Math.round(scaled)) < 1e-7) break;
      d++;
    }
    return d;
  }

  function fmtTick(value, step) {
    if (Math.abs(value) < 1e-9) return "0";
    return fixed(value, decimalsForStep(step));
  }

  function drawFrame(parts, f, sx, sy, xt, yt, xTitle, yTitle, chartTitle) {
    var w = f.x1 - f.x0, h = f.y1 - f.y0;
    parts.push('<rect x="' + f.x0 + '" y="' + f.y0 + '" width="' + w + '" height="' + h +
      '" fill="#fbfdff" stroke="#d3e0ec"/>');
    xt.values.forEach(function (t) {
      var x = sx(t).toFixed(2);
      parts.push('<line x1="' + x + '" y1="' + f.y0 + '" x2="' + x + '" y2="' + f.y1 +
        '" stroke="#e3edf6" stroke-width="1"/>');
    });
    yt.values.forEach(function (t) {
      var y = sy(t).toFixed(2);
      parts.push('<line x1="' + f.x0 + '" y1="' + y + '" x2="' + f.x1 + '" y2="' + y +
        '" stroke="#e3edf6" stroke-width="1"/>');
    });
    parts.push('<line x1="' + f.x0 + '" y1="' + f.y1 + '" x2="' + f.x1 + '" y2="' + f.y1 +
      '" stroke="#33475b" stroke-width="1.6"/>');
    parts.push('<line x1="' + f.x0 + '" y1="' + f.y0 + '" x2="' + f.x0 + '" y2="' + f.y1 +
      '" stroke="#33475b" stroke-width="1.6"/>');
    xt.values.forEach(function (t) {
      var x = sx(t);
      parts.push('<line x1="' + x.toFixed(2) + '" y1="' + f.y1 + '" x2="' + x.toFixed(2) + '" y2="' +
        (f.y1 + 4) + '" stroke="#33475b" stroke-width="1.2"/>');
      parts.push('<text x="' + x.toFixed(2) + '" y="' + (f.y1 + 19) + '" text-anchor="middle" font-size="11.5" fill="#33475b">' +
        esc(fmtTick(t, xt.step)) + '</text>');
    });
    yt.values.forEach(function (t) {
      var y = sy(t);
      parts.push('<line x1="' + (f.x0 - 4) + '" y1="' + y.toFixed(2) + '" x2="' + f.x0 + '" y2="' +
        y.toFixed(2) + '" stroke="#33475b" stroke-width="1.2"/>');
      parts.push('<text x="' + (f.x0 - 8) + '" y="' + (y + 4).toFixed(2) + '" text-anchor="end" font-size="11.5" fill="#33475b">' +
        esc(fmtTick(t, yt.step)) + '</text>');
    });
    parts.push('<text x="' + ((f.x0 + f.x1) / 2) + '" y="' + (f.H - 14) +
      '" text-anchor="middle" font-size="13" fill="#17344b">' + esc(xTitle) + '</text>');
    parts.push('<text x="16" y="' + ((f.y0 + f.y1) / 2) + '" text-anchor="middle" font-size="13" fill="#17344b" transform="rotate(-90 16 ' +
      ((f.y0 + f.y1) / 2) + ')">' + esc(yTitle) + '</text>');
    parts.push('<text x="' + ((f.x0 + f.x1) / 2) + '" y="24" text-anchor="middle" font-size="15" font-weight="600" fill="#103658">' +
      esc(chartTitle) + '</text>');
  }

  function drawLegend(parts, x, y, items) {
    var maxLen = 0;
    items.forEach(function (it) { maxLen = Math.max(maxLen, String(it.label).length); });
    var w = maxLen * 5.9 + 48, rowH = 18, h = 8 + items.length * rowH;
    parts.push('<rect x="' + x + '" y="' + y + '" width="' + w.toFixed(0) + '" height="' + h +
      '" rx="4" fill="#ffffff" fill-opacity="0.94" stroke="#d3e0ec"/>');
    items.forEach(function (it, i) {
      var cy = y + 14 + i * rowH;
      if (it.type === "line") {
        parts.push('<line x1="' + (x + 10) + '" y1="' + cy + '" x2="' + (x + 30) + '" y2="' + cy +
          '" stroke="' + it.color + '" stroke-width="' + (it.width || 2.4) + '"' +
          (it.dash ? ' stroke-dasharray="' + it.dash + '"' : '') + '/>');
      } else if (it.type === "square") {
        parts.push('<rect x="' + (x + 16) + '" y="' + (cy - 4) + '" width="8" height="8" fill="' +
          it.color + '" stroke="' + (it.stroke || "#8a3600") + '" stroke-width="1"/>');
      }
      parts.push('<text x="' + (x + 38) + '" y="' + (cy + 4) + '" font-size="11" fill="#17344b">' +
        esc(it.label) + '</text>');
    });
    return { w: w, h: h };
  }

  function drawQMarker(parts, f, qx, qy, label) {
    var lw = label.length * 5.8 + 14, lh = 20;
    var lx = qx + 12;
    if (lx + lw > f.x1 - 4) lx = qx - 12 - lw;
    if (lx < f.x0 + 4) lx = f.x0 + 4;
    if (lx + lw > f.x1 - 4) lw = f.x1 - f.x0 - 8;
    var ly = qy - 32;
    if (ly < f.y0 + 4) ly = qy + 14;
    if (ly + lh > f.y1 - 4) ly = f.y1 - lh - 4;
    parts.push('<line x1="' + qx.toFixed(2) + '" y1="' + qy.toFixed(2) + '" x2="' + qx.toFixed(2) +
      '" y2="' + f.y1 + '" stroke="#e6a56a" stroke-width="1" stroke-dasharray="3 3"/>');
    parts.push('<line x1="' + f.x0 + '" y1="' + qy.toFixed(2) + '" x2="' + qx.toFixed(2) + '" y2="' +
      qy.toFixed(2) + '" stroke="#e6a56a" stroke-width="1" stroke-dasharray="3 3"/>');
    parts.push('<rect x="' + (qx - 5).toFixed(2) + '" y="' + (qy - 5).toFixed(2) +
      '" width="10" height="10" fill="#d35400" stroke="#8a3600" stroke-width="1.2"/>');
    parts.push('<rect x="' + lx.toFixed(2) + '" y="' + ly.toFixed(2) + '" width="' + lw.toFixed(2) +
      '" height="' + lh + '" rx="3" fill="#ffffff" fill-opacity="0.94" stroke="#f0c9a8"/>');
    parts.push('<text x="' + (lx + 7).toFixed(2) + '" y="' + (ly + 14).toFixed(2) +
      '" font-size="11" fill="#7a3600">' + esc(label) + '</text>');
  }

  function linePath(points, sx, sy) {
    return points.map(function (p, i) {
      return (i === 0 ? "M" : "L") + sx(p[0]).toFixed(2) + "," + sy(p[1]).toFixed(2);
    }).join(" ");
  }

  /* ---------- Graph 1: Transfer characteristic + bias line (VGS-ID) ---------- */
  function buildTransferSVG(r, units) {
    var f = chartFrame(), device = r.device, threshold = r.threshold;
    var vgsq = r.vgsq, idqDisp = r.idq_display;
    var scale, xMin, xMax;
    if (device === "jfet") {
      scale = Math.max(1, Math.abs(vgsq - threshold));
      xMin = Math.min(threshold, vgsq) - 0.25 * scale;
      xMax = Math.max(0, vgsq) + 0.25 * scale;
    } else if (device === "dmosfet") {
      scale = Math.max(1, Math.abs(vgsq - threshold));
      xMin = Math.min(threshold, vgsq) - 0.25 * scale;
      xMax = Math.max(threshold + 0.8 * scale, vgsq + 0.35 * scale) + 0.15 * scale;
    } else {
      scale = Math.max(1, Math.abs(vgsq - threshold));
      xMin = Math.min(threshold, vgsq) - 0.35 * scale;
      xMax = Math.max(threshold + 1.2 * scale, vgsq + 0.4 * scale) + 0.1 * scale;
    }
    if (!(xMax > xMin)) xMax = xMin + 1;

    var curveXMax = device === "jfet" ? Math.min(xMax, 0) : xMax;
    var samples = 180, curve = [], maxCurve = 0;
    for (var i = 0; i <= samples; i++) {
      var vx = xMin + (curveXMax - xMin) * i / samples;
      var cur = deviceCurrent(device, r.params, vx);
      curve.push([vx, cur]);
      if (cur > maxCurve) maxCurve = cur;
    }
    var idssDisp = (device === "jfet" || device === "dmosfet") ? toDisplay(r.params.idss, "current", units) : 0;
    var baseline = units === "si" ? 0.0005 : 0.5;
    var yMax = Math.max(toDisplay(maxCurve, "current", units), idqDisp, idssDisp, baseline) * 1.12;
    if (!(yMax > 0)) yMax = 1;

    var sx = function (v) { return f.x0 + (v - xMin) / (xMax - xMin) * (f.x1 - f.x0); };
    var sy = function (v) { return f.y1 - v / yMax * (f.y1 - f.y0); };
    var xt = makeTicks(xMin, xMax, 5), yt = makeTicks(0, yMax, 5);

    var parts = ['<svg class="chart" viewBox="0 0 560 390" role="img" aria-label="Transfer characteristic and bias line with Q-point">'];
    parts.push('<defs><clipPath id="transfer-clip"><rect x="' + f.x0 + '" y="' + f.y0 +
      '" width="' + (f.x1 - f.x0) + '" height="' + (f.y1 - f.y0) + '"/></clipPath></defs>');
    drawFrame(parts, f, sx, sy, xt, yt, "VGS (V)", currentAxisLabel(units),
      "Transfer Characteristic × Bias Line");

    var xCut = sx(Math.max(xMin, Math.min(threshold, xMax)));
    if (xCut > f.x0 + 1) {
      parts.push('<rect x="' + f.x0 + '" y="' + f.y0 + '" width="' + (xCut - f.x0).toFixed(2) +
        '" height="' + (f.y1 - f.y0) + '" fill="#edf4fb"/>');
      if (xCut - f.x0 > 78) {
        parts.push('<text x="' + ((f.x0 + xCut) / 2).toFixed(2) + '" y="' + (f.y1 - 8) +
          '" text-anchor="middle" font-size="10.5" fill="#6f8aa1">Cutoff (ID = 0)</text>');
      }
      xt.values.forEach(function (t) {
        var x = sx(t).toFixed(2);
        parts.push('<line x1="' + x + '" y1="' + f.y0 + '" x2="' + x + '" y2="' + f.y1 +
          '" stroke="#dbe8f3" stroke-width="1"/>');
      });
      yt.values.forEach(function (t) {
        var y = sy(t).toFixed(2);
        parts.push('<line x1="' + f.x0 + '" y1="' + y + '" x2="' + f.x1 + '" y2="' + y +
          '" stroke="#dbe8f3" stroke-width="1"/>');
      });
    }

    var idAtTopInternal = toInternal(yMax, "current", units);
    var vgsTop = r.bias_c - r.bias_reff * idAtTopInternal;
    parts.push('<line x1="' + sx(r.bias_c).toFixed(2) + '" y1="' + sy(0).toFixed(2) + '" x2="' +
      sx(vgsTop).toFixed(2) + '" y2="' + sy(yMax).toFixed(2) +
      '" stroke="#d35400" stroke-width="2.3" stroke-dasharray="7 4" clip-path="url(#transfer-clip)"/>');

    var curveDisp = curve.map(function (p) { return [p[0], toDisplay(p[1], "current", units)]; });
    parts.push('<path d="' + linePath(curveDisp, sx, sy) +
      '" fill="none" stroke="#1d638b" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>');

    var qx = sx(vgsq), qy = sy(idqDisp);
    var qLabel = "Q (VGS = " + fixed(vgsq, 3) + " V, ID = " + fmtCurrent(idqDisp, units) + ")";
    drawQMarker(parts, f, qx, qy, qLabel);
    drawLegend(parts, f.x0 + 10, f.y0 + 10, [
      { type: "line", color: "#1d638b", width: 2.8, label: "Transfer characteristic" },
      { type: "line", color: "#d35400", width: 2.3, dash: "7 4", label: "Bias line" },
      { type: "square", color: "#d35400", stroke: "#8a3600", label: "Q-point" }
    ]);
    parts.push("</svg>");
    return parts.join("");
  }

  /* ---------- Graph 2: DC drain load line (VDS-ID) ---------- */
  function buildLoadLineSVG(r, units) {
    var f = chartFrame();
    var vdd = r.params.vdd, totalR = r.params.rd + r.params.rs;
    var vdsq = r.vdsq, idqDisp = r.idq_display;
    var dataMin = Math.min(0, vdsq), dataMax = Math.max(vdd, vdsq, 0);
    var pad = Math.max(0.5, (dataMax - dataMin) * 0.1);
    var xMin = vdsq < 0 ? dataMin - pad : 0;
    var xMax = dataMax + pad;
    if (!(xMax > xMin)) xMax = xMin + 1;

    var loadAtZero = totalR > 0 ? vdd / totalR : 0;
    var baseline = units === "si" ? 0.0005 : 0.5;
    var yMax = Math.max(toDisplay(loadAtZero, "current", units), idqDisp, baseline) * 1.12;
    if (!(yMax > 0)) yMax = 1;

    var sx = function (v) { return f.x0 + (v - xMin) / (xMax - xMin) * (f.x1 - f.x0); };
    var sy = function (v) { return f.y1 - v / yMax * (f.y1 - f.y0); };
    var xt = makeTicks(xMin, xMax, 5), yt = makeTicks(0, yMax, 5);

    var parts = ['<svg class="chart" viewBox="0 0 560 390" role="img" aria-label="DC drain load line with Q-point">'];
    parts.push('<defs><clipPath id="loadline-clip"><rect x="' + f.x0 + '" y="' + f.y0 +
      '" width="' + (f.x1 - f.x0) + '" height="' + (f.y1 - f.y0) + '"/></clipPath></defs>');
    drawFrame(parts, f, sx, sy, xt, yt, "VDS (V)", currentAxisLabel(units), "DC Drain Load Line");

    if ((r.status === "VALID" || r.status === "WARNING") && r.limit > 0) {
      var xSat = sx(Math.max(xMin, Math.min(r.limit, xMax)));
      parts.push('<rect x="' + f.x0 + '" y="' + f.y0 + '" width="' + Math.max(0, xSat - f.x0).toFixed(2) +
        '" height="' + (f.y1 - f.y0) + '" fill="#fff7e6"/>');
      parts.push('<rect x="' + xSat.toFixed(2) + '" y="' + f.y0 + '" width="' + Math.max(0, f.x1 - xSat).toFixed(2) +
        '" height="' + (f.y1 - f.y0) + '" fill="#f0faf4"/>');
      if (xSat - f.x0 > 66) {
        parts.push('<text x="' + ((f.x0 + xSat) / 2).toFixed(2) + '" y="' + (f.y1 - 8) +
          '" text-anchor="middle" font-size="10.5" fill="#9b6a18">Ohmic / triode</text>');
      }
      if (f.x1 - xSat > 72) {
        parts.push('<text x="' + ((xSat + f.x1) / 2).toFixed(2) + '" y="' + (f.y1 - 8) +
          '" text-anchor="middle" font-size="10.5" fill="#3f7d57">Saturation</text>');
      }
      parts.push('<line x1="' + xSat.toFixed(2) + '" y1="' + f.y0 + '" x2="' + xSat.toFixed(2) + '" y2="' + f.y1 +
        '" stroke="#7aa98a" stroke-width="1.2" stroke-dasharray="4 3"/>');
      parts.push('<text x="' + (xSat + 4).toFixed(2) + '" y="' + (f.y0 + 13) +
        '" font-size="10.5" fill="#3f7d57">VDS(sat) = ' + fixed(r.limit, 2) + ' V</text>');
      xt.values.forEach(function (t) {
        var x = sx(t).toFixed(2);
        parts.push('<line x1="' + x + '" y1="' + f.y0 + '" x2="' + x + '" y2="' + f.y1 +
          '" stroke="#e3edf6" stroke-width="1"/>');
      });
      yt.values.forEach(function (t) {
        var y = sy(t).toFixed(2);
        parts.push('<line x1="' + f.x0 + '" y1="' + y + '" x2="' + f.x1 + '" y2="' + y +
          '" stroke="#e3edf6" stroke-width="1"/>');
      });
    }

    if (totalR > 0) {
      var idAtXMin = (vdd - xMin) / totalR, idAtXMax = (vdd - xMax) / totalR;
      parts.push('<line x1="' + sx(xMin).toFixed(2) + '" y1="' + sy(toDisplay(idAtXMin, "current", units)).toFixed(2) +
        '" x2="' + sx(xMax).toFixed(2) + '" y2="' + sy(toDisplay(idAtXMax, "current", units)).toFixed(2) +
        '" stroke="#0c8078" stroke-width="2.8" clip-path="url(#loadline-clip)"/>');
    } else {
      parts.push('<line x1="' + sx(vdd).toFixed(2) + '" y1="' + sy(0).toFixed(2) + '" x2="' + sx(vdd).toFixed(2) +
        '" y2="' + sy(yMax).toFixed(2) + '" stroke="#0c8078" stroke-width="2.8" clip-path="url(#loadline-clip)"/>');
    }

    var qx = sx(vdsq), qy = sy(idqDisp);
    var qLabel = "Q (VDS = " + fixed(vdsq, 3) + " V, ID = " + fmtCurrent(idqDisp, units) + ")";
    drawQMarker(parts, f, qx, qy, qLabel);
    drawLegend(parts, f.x1 - 170, f.y0 + 10, [
      { type: "line", color: "#0c8078", width: 2.8, label: "DC Drain Load Line" },
      { type: "square", color: "#d35400", stroke: "#8a3600", label: "Q-point" }
    ]);
    parts.push("</svg>");
    return parts.join("");
  }

  /* ---------- Device + bias schematic (SVG) ---------- */
  function displayInput(values, key, units) {
    var n = Number(values[key]);
    return Number.isFinite(n) ? formatG(n) : (values[key] || "—");
  }

  function buildSchematicSVG(r, values, units) {
    var dev = r.device, bias = r.bias;
    var resS = resistanceSymbol(units);
    var parts = ['<svg class="circuit" viewBox="0 0 360 320" role="img" aria-label="' +
      esc(r.device_label + " " + r.bias_label + " circuit schematic") + '">'];
    function wire(x1, y1, x2, y2) {
      parts.push('<line class="wire" x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '"/>');
    }
    function dot(x, y) { parts.push('<circle class="node-dot" cx="' + x + '" cy="' + y + '" r="2.8"/>'); }
    function resistorV(x, yTop) {
      parts.push('<rect class="res" x="' + (x - 7) + '" y="' + yTop + '" width="14" height="32" rx="1.5"/>');
    }
    function resistorH(xLeft, y) {
      parts.push('<rect class="res" x="' + xLeft + '" y="' + (y - 7) + '" width="28" height="14" rx="1.5"/>');
    }
    function ground(x, y) {
      parts.push('<line class="gnd" x1="' + (x - 11) + '" y1="' + y + '" x2="' + (x + 11) + '" y2="' + y + '"/>');
      parts.push('<line class="gnd" x1="' + (x - 7) + '" y1="' + (y + 5) + '" x2="' + (x + 7) + '" y2="' + (y + 5) + '"/>');
      parts.push('<line class="gnd" x1="' + (x - 3) + '" y1="' + (y + 10) + '" x2="' + (x + 3) + '" y2="' + (y + 10) + '"/>');
    }
    function label(x, y, text, cls, anchor) {
      parts.push('<text class="' + (cls || "part-label") + '" x="' + x + '" y="' + y + '"' +
        (anchor ? ' text-anchor="' + anchor + '"' : '') + '>' + esc(text) + '</text>');
    }

    var railY = 32, topY = 112, botY = 188, midY = 150, chanX = 258, gndY = 274;
    var hasRs = bias === "self" || bias === "divider";

    // Top rail and VDD terminal
    if (bias === "divider") wire(86, railY, chanX, railY);
    else wire(chanX - 1, railY, chanX, railY);
    wire(chanX, railY, chanX, 20);
    parts.push('<circle class="terminal" cx="' + chanX + '" cy="16" r="3.5"/>');
    label(chanX + 12, 21, "VDD = " + displayInput(values, "vdd", units) + " V", "node-label", "start");

    // Drain resistor RD
    resistorV(chanX, 52);
    wire(chanX, railY, chanX, 52);
    wire(chanX, 84, chanX, topY);
    label(chanX + 18, 64, "RD", "part-label");
    label(chanX + 18, 78, displayInput(values, "rd", units) + " " + resS, "part-value");
    dot(chanX, topY);

    // Device channel + gate electrode / arrow
    if (dev === "jfet") {
      parts.push('<line class="channel" x1="' + chanX + '" y1="' + topY + '" x2="' + chanX + '" y2="' + botY + '"/>');
      parts.push('<polygon class="arrow" points="253,' + midY + ' 243,' + (midY - 7) + ' 243,' + (midY + 7) + '"/>');
    } else {
      parts.push('<line class="gateplate" x1="246" y1="128" x2="246" y2="172"/>');
      if (dev === "dmosfet") {
        parts.push('<line class="channel" x1="' + chanX + '" y1="' + topY + '" x2="' + chanX + '" y2="' + botY + '"/>');
      } else {
        parts.push('<line class="channel" x1="' + chanX + '" y1="' + topY + '" x2="' + chanX + '" y2="126"/>');
        parts.push('<line class="channel" x1="' + chanX + '" y1="142" x2="' + chanX + '" y2="158"/>');
        parts.push('<line class="channel" x1="' + chanX + '" y1="174" x2="' + chanX + '" y2="' + botY + '"/>');
      }
      // N-channel body arrow pointing into the channel, tied to source
      parts.push('<line class="wire" x1="' + chanX + '" y1="' + botY + '" x2="270" y2="' + botY + '"/>');
      parts.push('<line class="wire" x1="270" y1="' + botY + '" x2="270" y2="166"/>');
      parts.push('<line class="wire" x1="270" y1="166" x2="267" y2="166"/>');
      parts.push('<polygon class="arrow" points="260,166 269,161 269,171"/>');
    }
    label(chanX + 8, topY - 5, "D", "mini-label");
    label(chanX + 8, botY - 4, "S", "mini-label");
    label(chanX - 14, 140, "G", "mini-label", "end");

    // Source path and RS
    if (hasRs) {
      resistorV(chanX, 206);
      wire(chanX, botY, chanX, 206);
      wire(chanX, 238, chanX, gndY);
      label(chanX + 18, 220, "RS", "part-label");
      label(chanX + 18, 234, displayInput(values, "rs", units) + " " + resS, "part-value");
    } else {
      wire(chanX, botY, chanX, gndY);
      label(chanX + 18, 222, "RS = 0", "part-value");
    }
    ground(chanX, gndY);

    var gateEnd = dev === "jfet" ? 243 : 246;

    // Bias network + RG (1 MOhm, IG ~ 0)
    if (bias === "fixed") {
      parts.push('<circle class="terminal" cx="48" cy="' + midY + '" r="3.8"/>');
      label(48, 132, "VG = " + displayInput(values, "vg", units) + " V", "node-label", "middle");
      wire(48, midY, 66, midY);
      resistorH(66, midY);
      wire(94, midY, gateEnd, midY);
      label(80, 178, "RG = 1 MΩ", "mini-label", "middle");
    } else if (bias === "self") {
      wire(136, midY, gateEnd, midY);
      dot(136, midY);
      wire(136, midY, 136, 180);
      resistorV(136, 180);
      wire(136, 212, 136, gndY);
      ground(136, gndY);
      label(122, 191, "RG", "part-label", "end");
      label(122, 205, "1 MΩ", "part-value", "end");
    } else if (bias === "divider") {
      wire(86, railY, 86, 68);
      resistorV(86, 68);
      wire(86, 100, 86, midY);
      dot(86, midY);
      label(72, 80, "R1", "part-label", "end");
      label(72, 94, displayInput(values, "r1", units) + " " + resS, "part-value", "end");
      wire(86, midY, 86, 196);
      resistorV(86, 196);
      wire(86, 228, 86, gndY);
      ground(86, gndY);
      label(72, 208, "R2", "part-label", "end");
      label(72, 222, displayInput(values, "r2", units) + " " + resS, "part-value", "end");
      dot(86, railY);
      wire(86, midY, 104, midY);
      resistorH(104, midY);
      wire(132, midY, gateEnd, midY);
      label(118, 136, "RG", "part-label", "middle");
      label(118, 174, "1 MΩ", "part-value", "middle");
    } else {
      // Drain-to-gate feedback: RG from drain node to gate node
      dot(chanX, 100);
      wire(chanX, 100, 210, 100);
      resistorH(182, 100);
      wire(182, 100, 160, 100);
      wire(160, 100, 160, midY);
      wire(160, midY, gateEnd, midY);
      dot(160, midY);
      label(196, 88, "RG", "part-label", "middle");
      label(196, 123, "1 MΩ", "part-value", "middle");
    }

    parts.push("</svg>");
    return parts.join("");
  }

  /* ---------- DOM rendering ---------- */
  function updateUnitTabs() {
    document.querySelectorAll("[data-units]").forEach(function (btn) {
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

  function updateFieldVisibility() {
    var dev = currentDevice, bias = currentBias;
    var visible = {
      idss: dev !== "emosfet", vp: dev !== "emosfet",
      vt: dev === "emosfet", k: dev === "emosfet",
      vdd: true, rd: true,
      vg: bias === "fixed",
      rs: bias === "self" || bias === "divider",
      r1: bias === "divider", r2: bias === "divider"
    };
    document.querySelectorAll("tr[data-field]").forEach(function (row) {
      row.hidden = !visible[row.dataset.field];
    });
    document.querySelectorAll("[data-device-hint]").forEach(function (el) {
      var isEnhance = el.dataset.deviceHint === "enhancement";
      el.hidden = (dev === "emosfet") !== isEnhance;
    });
    document.querySelectorAll("[data-bias-hint]").forEach(function (el) {
      el.hidden = el.dataset.biasHint !== bias;
    });
  }

  function updateControls() {
    $("device").value = currentDevice;
    $("bias").value = currentBias;
    document.querySelectorAll("[data-device]").forEach(function (btn) {
      var active = btn.dataset.device === currentDevice;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
    document.querySelectorAll("[data-bias]").forEach(function (btn) {
      var b = btn.dataset.bias, ok = SUPPORTED_BIASES[currentDevice].indexOf(b) !== -1;
      var active = b === currentBias;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
      btn.disabled = !ok;
      btn.title = ok ? "Select " + BIAS_LABELS[b] : "Not supported for " + SHORT_DEVICE[currentDevice];
    });
    updateUnitTabs();
    updateUnitLabels();
    updateFieldVisibility();
    var legend = currentDevice === "jfet" ? "JFET — Shockley" :
      currentDevice === "dmosfet" ? "d-MOSFET — Shockley" : "e-MOSFET — threshold square law";
    $("device-legend").textContent = legend;
  }

  function deviceModelEq(device) {
    if (device === "jfet" || device === "dmosfet") {
      return "ID = IDSS (1 − VGS / VP)² for VGS > VP; ID = 0 for VGS ≤ VP (cutoff)";
    }
    return "ID = K (VGS − VT)² for VGS > VT; ID = 0 for VGS ≤ VT (cutoff)";
  }

  function biasRelationShort(bias) {
    if (bias === "fixed") return "VGS = VG";
    if (bias === "self") return "VGS = −ID · RS";
    if (bias === "divider") return "VG = VDD·R2/(R1+R2), VGS = VG − ID · RS";
    return "VG ≈ VD (IG ≈ 0), VGS = VDD − ID · (RD + RS)";
  }

  function checkEq(device) {
    if (device === "emosfet") {
      return "VDSQ ≥ VGSQ − VT  (saturation); cutoff when VGSQ ≤ VT";
    }
    return "VDSQ ≥ VGSQ − VP  (saturation); cutoff when VGSQ ≤ VP";
  }

  function biasFormulaText(r, units) {
    if (!r) return biasRelationShort(currentBias);
    var p = r.params, resS = resistanceSymbol(units);
    function rDisp(v) { return formatG(toDisplay(v, "resistance", units)) + " " + resS; }
    if (r.bias === "fixed") return "VGS = VG = " + fixed(p.vg, 3) + " V";
    if (r.bias === "self") return "VGS = −ID·RS   (RS = " + rDisp(p.rs) + ")";
    if (r.bias === "divider") {
      return "VG = VDD·R2/(R1+R2) = " + formatG(p.vdd) + "×" + rDisp(p.r2) + "/(" +
        rDisp(p.r1) + "+" + rDisp(p.r2) + ") = " + fixed(p.vg_node, 3) +
        " V ; VGS = VG − ID·RS";
    }
    return "VG ≈ VD = VDD − ID·RD (IG ≈ 0) ; VGS = VG − VS = VDD − ID·(RD + RS)";
  }

  function updateEquationBox(result, units, device, bias) {
    $("eq-device").textContent = deviceModelEq(device);
    $("eq-bias").textContent = biasRelationShort(bias);
    $("eq-check").textContent = checkEq(device);
    $("formula-note").textContent = biasFormulaText(result, units);
  }

  function badgeClass(status) {
    if (status === "VALID") return "badge badge-ok";
    if (status === "CUTOFF") return "badge badge-cutoff";
    if (status === "WARNING") return "badge badge-warn";
    return "badge badge-bad";
  }

  function renderResults(result, units) {
    var rows;
    if (!result) {
      rows = [
        ["IDQ", "—"], ["VGSQ", "—"], ["VDSQ", "—"],
        ["VG", "—"], ["VS", "—"], ["VD", "—"],
        ["STATUS", '<span class="badge">—</span>']
      ];
    } else {
      rows = [
        ["IDQ", esc(fmtCurrent(result.idq_display, units))],
        ["VGSQ", esc(fixed(result.vgsq, 3) + " V")],
        ["VDSQ", esc(fixed(result.vdsq, 3) + " V")],
        ["VG", esc(fixed(result.vg, 3) + " V")],
        ["VS", esc(fixed(result.vs, 3) + " V")],
        ["VD", esc(fixed(result.vd, 3) + " V")],
        ["STATUS", '<span class="' + badgeClass(result.status) + '">' + esc(result.status) + "</span>"]
      ];
    }
    $("results-body").innerHTML = rows.map(function (row) {
      return '<tr><th scope="row">' + row[0] + '</th><td class="value">' + row[1] + "</td></tr>";
    }).join("");
  }

  function renderNodeStrip(result, units) {
    if (!result) {
      $("node-strip").innerHTML = '<span class="hint">Node voltages appear after a valid analysis.</span>';
      return;
    }
    var chips = [
      ["VG", fixed(result.vg, 3) + " V"],
      ["VS", fixed(result.vs, 3) + " V"],
      ["VD", fixed(result.vd, 3) + " V"],
      ["VG − VS", fixed(result.vg - result.vs, 3) + " V = VGSQ"],
      ["VD − VS", fixed(result.vd - result.vs, 3) + " V = VDSQ"]
    ];
    $("node-strip").innerHTML = chips.map(function (c) {
      return '<span class="node-chip"><b>' + esc(c[0]) + "</b><code>" + esc(c[1]) + "</code></span>";
    }).join("");
  }

  function renderStatus(result, units) {
    if (!result) {
      return '<div class="banner banner-info" role="status"><strong>STATUS: —</strong>' +
        "<span>Fix the input errors above to compute the Q-point.</span></div>";
    }
    var th = result.threshold_name;
    var limitText = fixed(result.limit, 3);
    if (result.status === "VALID") {
      return '<div class="banner banner-active" role="status"><strong>STATUS: VALID — Saturation OK</strong>' +
        "<span>VDSQ = " + fixed(result.vdsq, 3) + " V ≥ VGSQ − " + th + " = " + limitText +
        " V. The Q-point is in the saturation region, so the device model applies.</span></div>";
    }
    if (result.status === "CUTOFF") {
      return '<div class="banner banner-cutoff" role="status"><strong>STATUS: CUTOFF — Device off</strong>' +
        "<span>" + esc(result.message) + "</span></div>";
    }
    if (result.status === "WARNING") {
      return '<div class="banner banner-warning" role="status"><strong>STATUS: WARNING — Operating region not verified</strong>' +
        "<span>" + esc(result.message) + "</span></div>";
    }
    if (result.status === "OUT_OF_MODEL") {
      return '<div class="banner banner-bad" role="status"><strong>STATUS: OUT_OF_MODEL — Not a verified Q-point</strong>' +
        "<span>" + esc(result.message) + "</span></div>";
    }
    return '<div class="banner banner-bad" role="status"><strong>STATUS: NO_ROOT — No physical solution</strong>' +
      "<span>" + esc(result.message) + "</span></div>";
  }

  function renderDetails(r, units) {
    if (!r) return "";
    var p = r.params, curS = currentSymbol(units), resS = resistanceSymbol(units), condS = conductanceSymbol(units);
    var th = r.threshold_name;
    var curDisp = function (v) { return fmtCurrent(toDisplay(v, "current", units), units); };
    var resDisp = function (v) { return formatG(toDisplay(v, "resistance", units)) + " " + resS; };
    var rows = [];
    if (r.device === "jfet" || r.device === "dmosfet") {
      rows.push(["Device model", "ID = IDSS (1 − VGS / VP)² for VGS > VP, else 0; IDSS = " +
        formatG(toDisplay(p.idss, "current", units)) + " " + curS + ", VP = " + formatG(p.vp) + " V"]);
    } else {
      rows.push(["Device model", "ID = K (VGS − VT)² for VGS > VT, else 0; K = " +
        formatG(toDisplay(p.k, "conductance", units)) + " " + condS + ", VT = " + formatG(p.vt) + " V"]);
    }
    if (r.bias === "fixed") {
      rows.push(["Bias relation", "VGS = VG = " + fixed(p.vg, 3) + " V"]);
    } else if (r.bias === "self") {
      rows.push(["Bias relation", "VGS = −ID·RS with RS = " + resDisp(p.rs)]);
    } else if (r.bias === "divider") {
      rows.push(["Bias relation", "VG = VDD·R2/(R1+R2) = " + formatG(p.vdd) + "×" + resDisp(p.r2) + "/(" +
        resDisp(p.r1) + "+" + resDisp(p.r2) + ") = " + fixed(p.vg_node, 3) +
        " V; VGS = VG − ID·RS with RS = " + resDisp(p.rs)]);
    } else {
      rows.push(["Bias relation", "VG ≈ VD = VDD − ID·RD (IG ≈ 0); VGS = VDD − ID·(RD + RS) with RD+RS = " +
        resDisp(p.rd + p.rs)]);
    }
    rows.push(["Gate resistor RG", "RG = 1 MΩ, IG ≈ 0 ⇒ no DC voltage drop across RG (gate reference only)."]);

    var rootRows = "", quadText;
    if (r.quadratic.mode === "cutoff") {
      quadText = "Zero-current gate bias c = " + fixed(r.bias_c, 3) + " V ≤ " + th + " = " +
        fixed(r.threshold, 3) + " V → cutoff. Unique root IDQ = 0, VGSQ = c.";
    } else if (r.quadratic.mode === "direct") {
      quadText = "Reff = 0 (fixed bias): VGS = VG directly. Evaluate device equation at VGS = " +
        fixed(r.vgsq, 3) + " V → IDQ = " + curDisp(r.idq) + ".";
    } else {
      quadText = "Substitute VGS = c − Reff·ID (c = " + fixed(r.bias_c, 3) + " V, Reff = " +
        resDisp(r.bias_reff) + ") into the device equation: a·ID² + b·ID + c = 0 with ID in mA; " +
        "a = " + r.quadratic.a.toExponential(4) + ", b = " + r.quadratic.b.toExponential(4) +
        ", c = " + r.quadratic.c.toExponential(4) + ".";
    }
    if (r.quadratic.roots.length) {
      rootRows = '<table class="compare root-table"><thead><tr><th>#</th><th>ID</th><th>VGS (V)</th>' +
        '<th>Root decision</th></tr></thead><tbody>' + r.quadratic.roots.map(function (rt, i) {
          return '<tr class="' + (rt.accepted ? "root-accepted" : "root-rejected") + '"><td>' + (i + 1) +
            "</td><td>" + esc(curDisp(rt.id)) + "</td><td>" + esc(fixed(rt.vgs, 3)) + "</td><td>" +
            (rt.accepted ? "ACCEPTED — " : "REJECTED — ") + esc(rt.reason) + "</td></tr>";
        }).join("") + "</tbody></table>";
    }

    var qRows = [
      ["IDQ", curDisp(r.idq)],
      ["VGSQ", "VGS = c − Reff·IDQ = " + fixed(r.vgsq, 3) + " V"],
      ["VDSQ", "VDS = VDD − IDQ·(RD+RS) = " + formatG(p.vdd) + " − " +
        fixed(toDisplay(r.idq, "current", units), units === "si" ? 6 : 3) + "×(" + resDisp(p.rd) + "+" + resDisp(p.rs) +
        ") = " + fixed(r.vdsq, 3) + " V"],
      ["VS", "VS = IDQ·RS = " + fixed(r.vs, 3) + " V"],
      ["VD", "VD = VDD − IDQ·RD = " + fixed(r.vd, 3) + " V"],
      ["VG", "VG = VS + VGSQ = " + fixed(r.vg, 3) + " V (check VG − VS = " + fixed(r.vg - r.vs, 3) + " V)"]
    ];
    var residual = r.idq - deviceCurrent(r.device, p, r.vgsq);
    qRows.push(["Device check", "IDQ − f(VGSQ) = " +
      toDisplay(residual, "current", units).toExponential(2) + " " + curS + " (≈ 0 confirms the root)"]);

    var checkText;
    if (r.status === "VALID") {
      checkText = "VDSQ = " + fixed(r.vdsq, 3) + " V ≥ VGSQ − " + th + " = " + fixed(r.limit, 3) +
        " V → PASS (saturation region; model valid).";
    } else if (r.status === "WARNING") {
      checkText = "VDSQ = " + fixed(r.vdsq, 3) + " V < VGSQ − " + th + " = " + fixed(r.limit, 3) +
        " V → FAIL (ohmic/triode region; saturation-region model not verified).";
    } else if (r.status === "CUTOFF") {
      checkText = "VGSQ = " + fixed(r.vgsq, 3) + " V ≤ " + th + " = " + fixed(r.threshold, 3) +
        " V → cutoff, ID = 0 (saturation check not applicable).";
    } else if (r.status === "OUT_OF_MODEL") {
      checkText = "VGSQ = " + fixed(r.vgsq, 3) +
        " V > 0 V → outside the N-channel JFET model (forward gate bias); not verified.";
    } else {
      checkText = "No physical intersection between the device equation and the bias relation in the conducting region.";
    }

    function htmlTable(list) {
      return '<table class="intermediate"><tbody>' + list.map(function (row) {
        return '<tr><th scope="row">' + esc(row[0]) + "</th><td>" + esc(row[1]) + "</td></tr>";
      }).join("") + "</tbody></table>";
    }

    return '<details class="details"><summary>Calculation details — equations, root selection, checks</summary>' +
      '<div class="detail-section"><h3>Model and bias setup</h3>' + htmlTable(rows) + "</div>" +
      '<div class="detail-section"><h3>Quadratic / root selection</h3>' +
      '<table class="intermediate"><tbody><tr><th scope="row">Substitution</th><td>' + esc(quadText) +
      "</td></tr></tbody></table>" + rootRows + "</div>" +
      '<div class="detail-section"><h3>Q-point and node voltages</h3>' + htmlTable(qRows) + "</div>" +
      '<div class="detail-section"><h3>Operating-region check</h3>' +
      '<table class="intermediate"><tbody><tr><th scope="row">Check</th><td>' + esc(checkText) +
      "</td></tr></tbody></table></div></details>";
  }

  function matchPreset(values, device, bias, units) {
    var found = null;
    CASE_ORDER.forEach(function (caseId) {
      var pr = PRESETS[caseId];
      if (pr.device !== device || pr.bias !== bias) return;
      var fields = requiredFields(device, bias);
      var ok = fields.every(function (k) {
        var kind = UNIT_DEPENDENT[k] || "voltage";
        var presetInternal = toInternal(Number(pr.values[k]), kind, "ma");
        var currentRaw = String(values[k] === undefined ? "" : values[k]).trim();
        if (currentRaw === "" || !NUMBER_RE.test(currentRaw)) return false;
        var currentInternal = toInternal(Number(currentRaw), kind, units);
        return Math.abs(presetInternal - currentInternal) <= 1e-9 * Math.max(1, Math.abs(presetInternal));
      });
      if (ok) found = caseId;
    });
    return found;
  }

  function renderAll(state) {
    var units = state.units, values = state.values, errors = state.errors, result = state.result;
    updateControls();

    $("error-slot").innerHTML = errors.length
      ? '<div class="banner banner-error" role="alert"><strong>Invalid input — please fix the following:</strong><ul>' +
        errors.map(function (e) { return "<li>" + esc(e) + "</li>"; }).join("") + "</ul></div>"
      : "";

    $("mode-label").textContent = units === "si"
      ? "A / Ω / V — IDSS in A, K in A/V²"
      : "mA / kΩ / V — IDSS in mA, K in mA/V²";

    var matched = result ? matchPreset(values, currentDevice, currentBias, units) : null;
    $("case-chip").textContent = matched || (result ? "Custom" : "—");
    document.querySelectorAll("[data-preset]").forEach(function (btn) {
      btn.classList.toggle("is-active", btn.dataset.preset === matched);
    });

    renderResults(result, units);
    renderNodeStrip(result, units);
    $("status-slot").innerHTML = renderStatus(result, units);
    updateEquationBox(result, units, currentDevice, currentBias);
    $("details-slot").innerHTML = renderDetails(result, units);

    if (!result) {
      $("schematic-slot").innerHTML = '<div class="placeholder"><p>Schematic appears after valid inputs.</p></div>';
      $("schematic-caption").textContent = "Schematic updates with inputs";
      $("transfer-slot").innerHTML = '<div class="placeholder"><p>No plot — fix the input errors above.</p></div>';
      $("loadline-slot").innerHTML = '<div class="placeholder"><p>No plot — fix the input errors above.</p></div>';
      $("transfer-hint").textContent = "Transfer characteristic and bias line appear after a successful analysis.";
      $("loadline-hint").textContent = "DC drain load line appears after a successful analysis.";
      return;
    }

    $("schematic-slot").innerHTML = buildSchematicSVG(result, values, units);
    $("schematic-caption").textContent = result.device_label + " · " + result.bias_label +
      " · RG = 1 MΩ (IG ≈ 0)" + (result.bias === "feedback" ? " · source grounded" : "");

    $("transfer-slot").innerHTML = buildTransferSVG(result, units);
    var tHint = "Blue: transfer characteristic (clamped to ID = 0 at cutoff). Orange dashed: bias line. " +
      "Square: Q-point on the same VGS–ID axes.";
    if (result.status === "CUTOFF") tHint += " Q lies in cutoff at ID = 0.";
    if (result.status === "OUT_OF_MODEL") tHint += " Q is outside the N-JFET model (VGS > 0).";
    $("transfer-hint").textContent = tHint;

    $("loadline-slot").innerHTML = buildLoadLineSVG(result, units);
    var lHint = "Teal: load line VDS = VDD − ID·(RD + RS), endpoints (VDD, 0) and (0, VDD/(RD+RS)). " +
      "Square: Q-point on the VDS–ID axes.";
    if (result.status === "CUTOFF") lHint += " Cutoff: Q sits at ID = 0, VDS = VDD.";
    if (result.status === "WARNING") lHint += " Q lies in the ohmic region: status is WARNING, not VALID.";
    $("loadline-hint").textContent = lHint;
  }

  /* ---------- Wiring ---------- */
  function readRawValues() {
    var values = {};
    FIELD_ORDER.forEach(function (k) { values[k] = $(k).value; });
    return values;
  }

  function writeValues(values) {
    FIELD_ORDER.forEach(function (k) {
      $(k).value = values[k] === undefined || values[k] === null ? "" : String(values[k]);
    });
  }

  function analyzeCurrent() {
    var raw = readRawValues();
    var input = { device: currentDevice, bias: currentBias };
    FIELD_ORDER.forEach(function (k) { input[k] = raw[k]; });
    renderAll(analyzeValues(input, currentUnits));
  }

  function loadPreset(caseId) {
    var pr = PRESETS[caseId];
    if (!pr) return;
    var vals = pr.values;
    if (currentUnits === "si") vals = convertValues(vals, "ma", "si");
    writeValues(vals);
    currentDevice = pr.device;
    currentBias = pr.bias;
    analyzeCurrent();
  }

  function init() {
    currentUnits = "ma";
    currentDevice = PRESETS.EE02.device;
    currentBias = PRESETS.EE02.bias;
    writeValues(PRESETS.EE02.values);

    $("analyze-form").addEventListener("submit", function (event) {
      event.preventDefault();
      analyzeCurrent();
    });
    FIELD_ORDER.forEach(function (k) {
      $(k).addEventListener("input", analyzeCurrent);
      $(k).addEventListener("change", analyzeCurrent);
    });

    document.querySelectorAll("[data-device]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentDevice = btn.dataset.device;
        if (SUPPORTED_BIASES[currentDevice].indexOf(currentBias) === -1) {
          currentBias = SUPPORTED_BIASES[currentDevice][0];
        }
        analyzeCurrent();
      });
    });

    document.querySelectorAll("[data-bias]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (btn.disabled) return;
        currentBias = btn.dataset.bias;
        analyzeCurrent();
      });
    });

    document.querySelectorAll("[data-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () { loadPreset(btn.dataset.preset); });
    });

    document.querySelectorAll("[data-units]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = btn.dataset.units;
        if (target === currentUnits) { analyzeCurrent(); return; }
        var converted = convertValues(readRawValues(), currentUnits, target);
        writeValues(converted);
        currentUnits = target;
        analyzeCurrent();
      });
    });

    analyzeCurrent();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  // Exposed for automated checks (not used by the UI itself).
  window.JfetLab06 = {
    analyzeValues: analyzeValues,
    convertValues: convertValues,
    deviceCurrent: deviceCurrent,
    PRESETS: PRESETS,
    CASE_ORDER: CASE_ORDER
  };
})();
