"use strict";
(function(){
var D = JSON.parse(document.getElementById("qc-data").textContent);
var OV = JSON.parse(document.getElementById("qc-overlay").textContent) || {};
OV.log = OV.log || [];
function el(i){ return document.getElementById(i); }
function esc(s){ return String(s == null ? "" : s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
function or(s){ return s ? esc(s) : '<span class="dim">—</span>'; }
function group(no){ return no.split(".")[0]; }
function sq(s){ return String(s || "").toUpperCase(); }
var DET = {}; D.dets.forEach(function(d){ DET[d.no] = d; });
var BY = {}; D.coqs.forEach(function(c){ BY[c.code] = c; });
var LIVE = D.coqs.filter(function(c){ return c.state !== "withdrawn"; });
/* the current certificate of a batch: the one no other certificate replaces */
LIVE.forEach(function(c){ if (c.sup && BY[c.sup.code]) BY[c.sup.code].replaced = c.code; });
var STATE = { issued:"Issued", signed:"Signed", open:"No signed scan on file", withdrawn:"Withdrawn" };
function st(c){ return '<span class="st ' + c.state + '">' + STATE[c.state] + (c.signed ? " " + c.signed : "") + "</span>"; }
function lot(c){ return c.lot || c.cb; }
function thc(c){ var r = c.rows.filter(function(r){ return r.no === "4"; })[0]; return r && r.res ? r.res.replace(/\s*%.*$/, "") + " %" : ""; }
function gaps(c, kinds){
  var o = []; c.rows.forEach(function(r){ if (kinds.indexOf(r.st) >= 0 && o.indexOf(group(r.no)) < 0) o.push(group(r.no)); }); return o; }
var GN = {1:"identification A",2:"identification B",3:"identification C",4:"THC",5:"CBD",6:"CBN",7:"foreign matter",8:"loss on drying",9:"microbiology",10:"mycotoxins",11:"heavy metals",12:"pesticides"};
function gname(c, kinds){
  /* mycotoxins are often tested as the total only; say which part is missing */
  return gaps(c, kinds).map(function(g){
    var all = c.rows.filter(function(r){ return group(r.no) === g && r.st !== "optional"; });
    var bad = all.filter(function(r){ return kinds.indexOf(r.st) >= 0; });
    return bad.length === all.length ? GN[g] : bad.map(function(r){ return DET[r.no].en; }).join(", ");
  }).join(", "); }
function codes(a){ return '<span class="codes">' + a.map(esc).join(" · ") + "</span>"; }
function goto(code){ select("coq"); el("q-coq").value = code; F.coq = "all"; paintF("coq"); OPEN = code; coq(); }
document.addEventListener("click", function(e){ var b = e.target.closest("[data-go]"); if (b) goto(b.dataset.go); });
function link(code){ return '<button type="button" class="row" data-go="' + esc(code) + '">' + esc(code) + "</button>"; }

/* ---------- tabs ---------- */
var TABS = ["over","reg","coq","icoa","ecoa","spec","log"];
function select(k){ TABS.forEach(function(t){ var on = t === k; el("t-" + t).setAttribute("aria-selected", on); el("t-" + t).tabIndex = on ? 0 : -1; el("p-" + t).classList.toggle("hide", !on); }); }
TABS.forEach(function(k, i){ el("t-" + k).addEventListener("click", function(){ select(k); });
  el("t-" + k).addEventListener("keydown", function(e){ var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (d){ var n = TABS[(i + d + TABS.length) % TABS.length]; select(n); el("t-" + n).focus(); } }); });
select("over");

/* ---------- filters ---------- */
var F = { reg:"all", coq:"all", ecoa:"all" }, FX = {
  reg: [["all","All",function(){return true;}],["gap","Something not tested",function(c){return gaps(c,["nt"]).length>0;}],["pend","Waiting",function(c){return gaps(c,["pending"]).length>0;}],["open","No signed scan",function(c){return c.state==="open";}]],
  coq: [["all","All",function(){return true;}],["cur","Current",function(c){return c.state!=="withdrawn"&&!c.replaced;}],["issued","Issued",function(c){return c.state==="issued";}],["signed","Signed",function(c){return c.state==="signed";}],["open","No signed scan",function(c){return c.state==="open";}],["gone","Withdrawn",function(c){return c.state==="withdrawn";}]],
  ecoa: [["all","All",function(){return true;}]].concat(["IPH","CNP","Farmahem","Phytosanitary"].map(function(l){ return [l,l,function(e){return e.lab===l;}]; })) };
var SRC = { reg: LIVE.filter(function(c){ return !c.replaced; }), coq: D.coqs, ecoa: D.ecoa };
var DRAW = {};
function paintF(k){ el("f-" + k).innerHTML = FX[k].map(function(f){
  return '<button type="button" class="chip" data-k="' + f[0] + '" aria-pressed="' + (F[k] === f[0]) + '">' + f[1] + '<span class="c">' + SRC[k].filter(f[2]).length + "</span></button>"; }).join(""); }
["reg","coq","ecoa"].forEach(function(k){ el("f-" + k).addEventListener("click", function(e){ var b = e.target.closest("button"); if (!b) return; F[k] = b.dataset.k; paintF(k); DRAW[k](); }); });
function rows(k, src, text){ var q = sq(el("q-" + k).value).trim().split(/\s+/).filter(Boolean);
  var f = FX[k] ? FX[k].filter(function(x){ return x[0] === F[k]; })[0][2] : function(){ return true; };
  var out = src.filter(function(x){ var t = sq(text(x)); return f(x) && q.every(function(w){ return t.indexOf(w) >= 0; }); });
  el("cnt-" + k).textContent = out.length + " of " + src.length; el("e-" + k).classList.toggle("hide", out.length > 0); return out; }

/* ---------- batches ---------- */
SRC.reg.sort(function(a,b){ return lot(a) < lot(b) ? -1 : 1; });
DRAW.reg = function(){ el("b-reg").innerHTML = rows("reg", SRC.reg, function(c){ return [c.lot,c.cb,c.strain,c.code,c.sup&&c.sup.code].join(" "); }).map(function(c){
  var g = gname(c, ["nt"]), p = gname(c, ["pending"]);
  return "<tr><td class=code>" + esc(lot(c)) + "</td><td class=code>" + esc(c.cb) + "</td><td>" + esc(c.strain) + "</td><td>" + (c.tr ? "T" + c.tr : '<span class="dim">none</span>') + "</td><td>" + link(c.code) + '<span class="sub"> ' + esc(c.issue) + "</span></td><td>" + st(c) + "</td><td class=code>" + or(thc(c)) + "</td><td>" + (c.sup ? link(c.sup.code) : or("")) + "</td><td>" + (g ? esc(g) : "") + (p ? '<span class="why pending">waiting: ' + esc(p) + "</span>" : "") + (!g && !p ? or("") : "") + "</td></tr>"; }).join(""); };

/* ---------- certificates of quality ---------- */
var OPEN = null, MARK = { ok:"✓", nt:"n/t", pending:"…", over:"!", ruled:"!" };
function worst(c, g){ var s = c.rows.filter(function(r){ return group(r.no) === g && r.st !== "optional"; }).map(function(r){ return r.st; });
  return ["over","ruled","pending","nt","ok"].filter(function(k){ return s.indexOf(k) >= 0; })[0] || "nt"; }
function unit(no, res){ if (/LOQ/.test(res) && !/\d/.test(res) || !/^[\d<]/.test(res) || /[a-z%]\/|%|kg|CFU/.test(res)) return res;
  return res + (/^[4568]$/.test(no) ? " %" : /^9/.test(no) ? " CFU/g" : /^10/.test(no) ? " µg/kg" : /^11/.test(no) ? " mg/kg" : ""); }
function detail(c){
  var f = [["Production batch", lot(c)],["Cultivation batch", c.cb],["Manufactured", c.md],["Packaged", c.pk],["Product code", c.pcode],["Specification", c.spec],["Internal certificate", c.icoa || "none"],
    ["Replaces", c.sup ? c.sup.code + " of " + c.sup.date : ""],["Replaced by", c.replaced || ""],["Values from", c.scan ? "approved scan and register" : "register"]];
  return '<tr class="x"><td colspan="18"><div class="xw"><div class="facts">' + f.filter(function(x){ return x[1]; }).map(function(x){ return "<span><b>" + x[0] + "</b> " + esc(x[1]) + "</span>"; }).join("") + "</div>" +
    "<table><thead><tr><th>№</th><th>Parameter</th><th>Limit</th><th>Result</th><th>Certificate</th><th>Laboratory</th></tr></thead><tbody>" + c.rows.map(function(r){ var d = DET[r.no];
      if (r.st === "optional") return "";
      var cr = r.no === "4" ? (r.crit || "per potency grade") : d.crit.split(" | ")[0];
      if (/^[123]$/.test(r.no)) cr = "Conforms to Ph. Eur. monograph 3028"; if (r.no === "7") cr = "≤ 2.0 % (25–50 g), leaves < 1 cm, no seeds";
      return "<tr><td class=code>" + r.no + "</td><td>" + esc(d.en) + "</td><td>" + esc(cr) + '</td><td class="' + (r.st === "ok" ? "" : "g s-" + r.st) + '" style="text-align:left!important">' + (r.res ? "<b>" + esc(unit(r.no, r.res)) + "</b>" : r.st === "pending" ? "waiting" : "n/t") + (r.why ? '<span class="why' + (r.st === "pending" ? " pending" : "") + '">' + esc(r.why) + "</span>" : "") + "</td><td class=code>" + or(r.doc) + (r.doc && r.dd ? '<span class="why">' + esc(r.dd) + "</span>" : "") + "</td><td>" + or(r.doc ? r.lab : "") + "</td></tr>"; }).join("") + "</tbody></table></div></td></tr>"; }
function coq(){ el("b-coq").innerHTML = rows("coq", D.coqs, function(c){ return [c.code,c.lot,c.cb,c.strain,c.spec,c.pcode,c.icoa,c.issue].join(" "); }).map(function(c){
  var on = OPEN === c.code, gone = c.state === "withdrawn", h = '<tr><td><button type="button" class="row" data-c="' + c.code + '" aria-expanded="' + on + '">' + c.code + "</button>" + (c.replaced ? '<span class="why">replaced by ' + c.replaced.slice(-3) + "</span>" : "") + "</td><td class=code>" + (gone ? or("") : esc(c.issue)) + (c.ooo ? '<span class="why">number out of date order</span>' : "") + "</td><td class=code>" + esc(lot(c)) + "</td><td>" + esc(c.strain) + "</td><td>" + st(c) + "</td>";
  if (gone) return h + '<td colspan="13" class="sub">One testing campaign on record, so one certificate. The number carries no certificate.</td></tr>';
  h += "<td class=code>" + or(thc(c)) + "</td>";
  for (var g = 1; g <= 12; g++){ var w = worst(c, String(g)); h += '<td class="g s-' + w + '" title="' + GN[g] + '">' + MARK[w] + "</td>"; }
  return h + "</tr>" + (on ? detail(c) : ""); }).join(""); }
DRAW.coq = coq;
el("b-coq").addEventListener("click", function(e){ var b = e.target.closest("[data-c]"); if (!b) return; OPEN = OPEN === b.dataset.c ? null : b.dataset.c; coq();
  var n = el("b-coq").querySelector('[data-c="' + b.dataset.c + '"]'); if (n) n.focus(); });

/* ---------- internal certificates ---------- */
DRAW.icoa = function(){ el("b-icoa").innerHTML = rows("icoa", D.icoas, function(c){ return [c.code,c.coq,c.lot,c.cb,c.strain].join(" "); }).map(function(c){
  return "<tr><td class=code>" + esc(c.code) + "</td><td class=code>" + or(c.issue) + "</td><td class=code>" + or(c.tested) + "</td><td>" + link(c.coq) + "</td><td class=code>" + esc(c.lot || c.cb) + "</td><td>" + esc(c.strain) + "</td><td>" + esc(c.scope.join(", ")) + "</td></tr>"; }).join(""); };
var none = LIVE.filter(function(c){ return !c.icoa; });
el("noicoa").innerHTML = "That is the case for " + none.length + " certificates of quality:" + codes(none.map(function(c){ return c.code; }));

/* ---------- laboratory certificates ---------- */
var ALL = false;
DRAW.ecoa = function(){ var r = rows("ecoa", D.ecoa, function(c){ return [c.code,c.lab,c.lots.join(" "),c.strain,c.par.join(" "),c.coq.join(" ")].join(" "); });
  var n = ALL ? r.length : 100; el("m-ecoa").classList.toggle("hide", r.length <= n);
  el("b-ecoa").innerHTML = r.slice(0, n).map(function(c){ return "<tr><td class=code>" + (/^https:\/\/drive\.google\.com\//.test(c.url) ? '<a href="' + esc(c.url) + '" target="_blank" rel="noopener">' + esc(c.code) + "</a>" : esc(c.code)) + "</td><td class=code>" + esc(c.date) + "</td><td>" + esc(c.lab) + "</td><td class=code>" + esc(c.lots.join(", ")) + "</td><td>" + or(c.par.join(", ")) + "</td><td>" + (c.coq.length ? c.coq.map(link).join("<br>") : '<span class="dim">not cited</span>') + "</td></tr>"; }).join(""); };
el("m-ecoa").addEventListener("click", function(){ ALL = true; DRAW.ecoa(); });

/* ---------- specification ---------- */
var WHO = {1:"internal certificate, or CNP where it tested it",2:"internal certificate, or CNP where it tested it",3:"the certificate that tested the cannabinoids",4:"CNP or Farmahem",5:"CNP or Farmahem",6:"CNP or Farmahem",7:"internal certificate, or CNP where it tested it",8:"CNP or Farmahem; internal where done in house",9:"IPH",10:"IPH (total aflatoxins) or Farmahem (all three)",11:"IPH",12:"IPH or State Phytosanitary Laboratory"};
el("b-dets").innerHTML = D.dets.map(function(d){ var c = d.crit.split(" | ")[0]; return "<tr><td class=code>" + d.no + "</td><td>" + esc(d.en) + '<span class="sub mk"> ' + esc(d.mk) + "</span></td><td>" + esc(d.method) + "</td><td>" + esc(d.no === "4" ? "Within the potency grade (table below)" : d.crit) + (/^9\.[67]$/.test(d.no) ? '<span class="why">printed where the laboratory reports it</span>' : "") + "</td><td>" + WHO[group(d.no)] + "</td></tr>"; }).join("");
DRAW.spec = function(){ el("b-spec").innerHTML = rows("spec", D.sheets, function(s){ return s.code + " " + s.strain + " " + s.product_code; }).map(function(s){
  var ph = s.phenotype.charAt(0) + s.phenotype.slice(1).toLowerCase(), dm = /DETERMINED/.test(s.dominance) ? "" : s.dominance;
  return "<tr><td class=code>" + esc(s.code) + "</td><td>" + esc(s.strain) + "</td><td>" + esc(s.grade) + "</td><td class=code>" + s.nominal.toFixed(2) + " ± " + s.tolerance.toFixed(2) + " %</td><td class=code>" + esc(s.window) + "</td><td class=code>" + esc(s.product_code) + "</td><td>" + esc(ph) + (dm ? '<span class="sub"> · ' + esc(dm) + "</span>" : "") + "</td></tr>"; }).join(""); };

/* ---------- overview ---------- */
el("gen").textContent = D.as_of; el("last").textContent = D.last_issue; el("sop").textContent = D.in_use; el("fp").textContent = D.fp;
var nS = function(k){ return D.coqs.filter(function(c){ return c.state === k; }).length; };
var res = 0, over = 0; LIVE.forEach(function(c){ c.rows.forEach(function(r){ if (r.res) res++; if (r.st === "over") over++; }); });
el("kpis").innerHTML = [["Batches", SRC.reg.length, LIVE.length + " certificates of quality"],["Issued", nS("issued"), "tranches 1 and 2"],["Signed", nS("signed"), "tranche 3"],["No signed scan on file", nS("open"), "tranche 3 and lots in no tranche"],["Results over a limit", over, "of " + res.toLocaleString("en-GB") + " printed results"]]
  .map(function(k){ return '<div class="kpi"><div class="k">' + k[0] + '</div><div class="v">' + k[1] + '</div><div class="d">' + k[2] + "</div></div>"; }).join("");
var P = [];
LIVE.forEach(function(c){ var p = c.rows.filter(function(r){ return r.st === "pending"; }); if (p.length) P.push(["<b>" + esc(lot(c)) + " " + esc(c.strain) + ": " + esc(gname(c, ["pending"])) + " waiting.</b> " + esc(p[0].why.charAt(0).toUpperCase() + p[0].why.slice(1)) + ".", [c.code]]); });
var chk = LIVE.filter(function(c){ return c.rows.some(function(r){ return /to be corrected|reads differently/.test(r.why || ""); }); });
if (chk.length) P.push(["<b>" + chk.length + " issued certificates have a value or source to be checked.</b> The rows are marked where you open the certificate.", chk.map(function(c){ return c.code; })]);
var nt = SRC.reg.filter(function(c){ return gaps(c, ["nt"]).length; });
if (nt.length) P.push(["<b>" + nt.length + " batches have a parameter that no certificate covers</b> on their current certificate of quality.", nt.map(function(c){ return lot(c) + ": " + gname(c, ["nt"]); })]);
var ro = LIVE.filter(function(c){ return c.rows.some(function(r){ return r.st === "ruled" || r.st === "over"; }); });
ro.forEach(function(c){ var r = c.rows.filter(function(r){ return r.st === "ruled" || r.st === "over"; })[0]; P.push(["<b>" + esc(lot(c)) + " " + esc(c.strain) + ": " + esc(DET[r.no].en) + " " + esc(unit(r.no, r.res)) + ".</b> " + esc(r.why.charAt(0).toUpperCase() + r.why.slice(1)) + ".", [c.code]]); });
var op = SRC.reg.filter(function(c){ return c.state === "open"; });
P.push(["<b>" + op.length + " batches have a current certificate with no signed scan on file.</b> Either it is not signed yet or the signed copy has not been scanned.", op.map(function(c){ return c.code + " " + lot(c); })]);
if (D.order.length) P.push(["<b>" + D.order.length + " certificate numbers are out of date order.</b> Renumbering is for the Head of QC to decide.", D.order.map(function(o){ return "CoQ-PP_26" + o.code.replace(/^CoQ-PP_26/, "") + " of " + o.date; })]);
el("points").innerHTML = P.map(function(p){ return "<li>" + p[0] + codes(p[1]) + "</li>"; }).join("");
var SUPS = "⁰¹²³⁴⁵⁶⁷⁸⁹";
function num(s){ s = String(s).replace(",", "."); var m = /^(\d+(?:\.\d+)?)\s*[×x]\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)/.exec(s);
  if (m) return parseFloat(m[1]) * Math.pow(10, parseInt(m[2].split("").map(function(c){ return SUPS.indexOf(c); }).join(""), 10));
  m = /^(\d+(?:\.\d+)?)/.exec(s); return m ? parseFloat(m[1]) : null; }
el("micro").innerHTML = D.dets.filter(function(d){ return group(d.no) === "9"; }).map(function(d){ var top = null, o = 0, n = 0;
  LIVE.forEach(function(c){ c.rows.forEach(function(r){ if (r.no !== d.no || !r.res) return; n++; if (r.st === "over") o++; var v = num(r.res); if (v !== null && (!top || v > top.v)) top = { v:v, r:r }; }); });
  if (d.no === "9.3") { top = null; LIVE.forEach(function(c){ c.rows.forEach(function(r){ var m = r.no === d.no && /^<\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹]*)/.exec(r.res); if (!m) return;
    var v = Math.pow(10, m[1] ? SUPS.indexOf(m[1]) : 1); if (!top || v > top.v) top = { v:v, r:r }; }); }); }
  return "<tr><td>" + esc(d.en) + "</td><td>" + esc(d.crit.replace(" | Отсуство", "")) + "</td><td class=code>" + (top ? esc(unit(d.no, top.r.res)) : "Absent in all " + n) + "</td><td class=code>" + (top ? esc(top.r.doc) : or("")) + "</td><td>" + (o || "none") + "</td></tr>"; }).join("");

/* ---------- desk log ---------- */
function log(){ el("b-log").innerHTML = OV.log.slice().reverse().map(function(l){
  var k = l.action, d = l.detail, old = !l.kind;
  return "<tr><td class=code>" + esc(l.at) + "</td><td>" + esc(l.by) + "</td><td>" + esc(l.kind || k) + "</td><td>" + (l.lot ? "<b>" + esc(l.lot) + "</b> " : "") + (l.doc ? '<span class="code">' + esc(l.doc) + "</span> " : "") + esc(d) + "</td><td>" + (old ? '<span class="dim">earlier page; the register now governs</span>' : l.done ? "Entered in the register " + esc(l.done) : "Waiting to be entered") + "</td></tr>"; }).join(""); }
var ART = null, BUSY = false;
function msg(t, bad){ el("lf-msg").textContent = t; el("lf-msg").className = "deskmsg" + (bad ? " bad" : ""); }
function ro_(){ el("lf-go").disabled = true; msg("Only the owner can save entries, in the published page.", false); }
if (window.claude && typeof window.claude.use === "function") window.claude.use("artifact").then(function(a){ ART = a; if (!a) ro_(); }, ro_); else ro_();
try { el("lf-by").value = localStorage.getItem("qc-by") || ""; } catch (e) {}
function page(){ var b64 = el("qc-shell").textContent.trim(), bin = atob(b64), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  var A = "@" + "@", t = new TextDecoder("utf-8").decode(u);
  return t.split(A + "DATA" + A).join(el("qc-data").textContent).split(A + "OVERLAY" + A).join(JSON.stringify(OV).replace(/</g, "\\u003c")).split(A + "SHELL" + A).join(b64); }
el("lf").addEventListener("submit", function(e){ e.preventDefault(); if (!ART || BUSY) return;
  var v = function(i){ return el(i).value.trim(); }; if (!v("lf-by") || !v("lf-txt")) return msg("Enter your initials and the details.", true);
  var d = new Date(), z = function(n){ return (n < 10 ? "0" : "") + n; };
  OV.log.push({ at: z(d.getDate()) + "." + z(d.getMonth() + 1) + "." + d.getFullYear() + " " + z(d.getHours()) + ":" + z(d.getMinutes()), by: v("lf-by"), kind: v("lf-kind"), lot: v("lf-lot"), doc: v("lf-doc"), detail: v("lf-txt") });
  try { localStorage.setItem("qc-by", v("lf-by")); } catch (x) {}
  BUSY = true; el("lf-go").disabled = true; msg("Saving…");
  ART.publish(page()).then(function(){ BUSY = false; el("lf-go").disabled = false; el("lf-txt").value = ""; msg("Saved."); log(); el("n-log").textContent = OV.log.length; }, function(err){ BUSY = false; OV.log.pop(); el("lf-go").disabled = false;
    var c = err && err.code; if (c === "not_writer" || c === "not_granted" || c === "consent_required") return ro_();
    msg(c === "conflict" ? "A newer version was published meanwhile. Reload the page and save again." : c === "rate_limited" ? "Too many saves in a short time. Wait a moment and save again." : "Not saved. Try again.", true); }); });

/* ---------- theme, first paint ---------- */
(function(){ var r = document.documentElement, b = el("thm"), l = el("thm-t"), m = window.matchMedia("(prefers-color-scheme:dark)");
  function now(){ return r.dataset.theme || (m.matches ? "dark" : "light"); } function p(){ l.textContent = now() === "dark" ? "Light" : "Dark"; }
  b.addEventListener("click", function(){ r.dataset.theme = now() === "dark" ? "light" : "dark"; p(); }); m.addEventListener("change", p); p(); })();
["reg","coq","ecoa"].forEach(paintF);
["reg","coq","icoa","ecoa","spec"].forEach(function(k){ DRAW[k](); el("q-" + k).addEventListener("input", function(){ DRAW[k](); }); });
log();
el("n-reg").textContent = SRC.reg.length; el("n-coq").textContent = D.coqs.length; el("n-icoa").textContent = D.icoas.length; el("n-ecoa").textContent = D.ecoa.length; el("n-spec").textContent = D.sheets.length; el("n-log").textContent = OV.log.length;
})();
