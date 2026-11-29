"""Turn a student's existing page into an app page whose progress saves to the database.
Usage: python3 build_page.py <source.html> <out.html>"""
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()

def rep(old, new, count=1, optional=False):
    global s
    n = s.count(old)
    if n != count:
        if optional and n == 0:
            print("skip (not in this page):", old[:60].replace("\n", " ")); return
        raise SystemExit(f"patch point found {n}x (expected {count}): {old[:70]!r}")
    s = s.replace(old, new)

# 0) older page template (Michael, Oct 2026): package {name,total,start,skip} -> pack {size,start,paid,skip,add}
if "const K = P.package, used" in s:
    rep("  return Math.min(K.total, n);", "  return Math.min(K.size, n);")
    rep("const K = P.package, used = K ? packUsed(K) : 0, left = K ? K.total - used : 0;",
        "const K = P.pack, used = K ? packUsed(K) : 0, left = K ? K.size - used : 0;")
    if "' из '+K.total" in s:   # Russian interface
        rep("<b>'+esc(K.name)+'</b>", "<b>'+(K.paid ? 'Оплачен пакет: ' : 'Пакет: ')+K.size+' уроков</b>")
        rep("' из '+K.total+' уроков прошло\">'+Array.from({length:K.total}", "' из '+K.size+' уроков прошло\">'+Array.from({length:K.size}")
    else:                        # English interface (Lilia, Nov 2026)
        rep("<b>'+esc(K.name)+'</b>", "<b>'+(K.paid ? 'Paid package: ' : 'Package: ')+K.size+' lessons</b>")
        rep("' of '+K.total+' lessons done\">'+Array.from({length:K.total}", "' of '+K.size+' lessons done\">'+Array.from({length:K.size}")

# 1) profile comes from the database (Stacy/Claude edit it there, no redeploy)
_a = s.index("const PROFILE = {"); _b = s.index("\n};", _a) + 3
s = s[:_b] + "\ntry{ Object.assign(PROFILE, window.__PROFILE || {}); }catch(e){}" + s[_b:]
# 2) card progress: server first, then this phone; every save also goes to the server
rep('try{ const raw = JSON.parse(localStorage.getItem(KEY)||"null"); if(raw && raw.s) store = Object.assign(store, raw); }catch(e){}',
    'try{ const raw = (window.__STATE && window.__STATE.cards) || JSON.parse(localStorage.getItem(KEY)||"null"); if(raw && raw.s) store = Object.assign(store, raw); }catch(e){}')
rep('const save = () => { try{ localStorage.setItem(KEY, JSON.stringify(store)); }catch(e){} };',
    'const save = () => { try{ localStorage.setItem(KEY, JSON.stringify(store)); }catch(e){} try{ window.__sync && __sync("cards", store); }catch(e){} };')
# 3) diary: same
rep('try{ var r = JSON.parse(localStorage.getItem(DK)||"null"); if(r && r.e) D = {e:r.e||{}, sent:r.sent||{}}; }catch(e){}',
    'try{ var r = (window.__STATE && window.__STATE.diary) || JSON.parse(localStorage.getItem(DK)||"null"); if(r && r.e) D = {e:r.e||{}, sent:r.sent||{}}; }catch(e){}', optional=True)
rep('function dsave(){ try{ localStorage.setItem(DK, JSON.stringify(D)); }catch(e){} }',
    'function dsave(){ try{ localStorage.setItem(DK, JSON.stringify(D)); }catch(e){} try{ window.__sync && __sync("diary", D); }catch(e){} }', optional=True)
# 4) "I've paid" button after the payment/package blocks render
rep('    PROFILE.lessons.forEach(l=>{ if(WD.indexOf(l.day)===new Date(t).getUTCDay() && ended(d, l.time)) n++; });',
    '    PROFILE.lessons.forEach(l=>{ if((l.from && d < l.from) || (l.until && d > l.until)) return; if(WD.indexOf(l.day)===new Date(t).getUTCDay() && ended(d, l.time)) n++; });', optional=True)
# app homework is done only when sent from its own page; no hand tick for it
rep('const hwDone = id => !!(store.hw||{})[id] || !!((PROFILE.homework||[]).find(h=>h.id===id)||{}).done;',
    '/* Homework that saves on its own page (url inside the app) is done only when it was SENT there (store.hwServer, set by the server).\n   Other homework (links to other sites) can be ticked by hand. */\nconst hwInApp = h => !!(h && h.url && !/^https?:/.test(h.url));\nconst hwDone = id => { const h = (PROFILE.homework||[]).find(h=>h.id===id)||{}; return !!h.done || (hwInApp(h) ? !!(store.hwServer||{})[id] : !!(store.hw||{})[id]); };', optional=True)
rep('(h.done?\'<span class="due">✓ Сделано</span>\':\'<button class="donebtn" data-hw="\'+esc(h.id)+\'" aria-pressed="\'+d+\'">\'+(d?\'✓ Сделано\':\'Отметить как сделанное\')+\'</button>\')',
    '(h.done||(hwInApp(h)&&d)?\'<span class="due">✓ Сделано</span>\':hwInApp(h)?\'<span></span>\':\'<button class="donebtn" data-hw="\'+esc(h.id)+\'" aria-pressed="\'+d+\'">\'+(d?\'✓ Сделано\':\'Отметить как сделанное\')+\'</button>\')', optional=True)
rep('\'<button class="donebtn" data-hw="\'+esc(h.id)+\'" aria-pressed="\'+d+\'">\'+(d?\'✓ Done\':\'Mark as done\')+\'</button></div></div>\'; };',
    '(hwInApp(h) ? (d?\'<span class="due">✓ Done</span>\':\'<span></span>\') : \'<button class="donebtn" data-hw="\'+esc(h.id)+\'" aria-pressed="\'+d+\'">\'+(d?\'✓ Done\':\'Mark as done\')+\'</button>\')+\'</div></div>\'; };', optional=True)
# same, English page with an "Earlier homework" list (Lilia, Nov 2026)
rep('const hwDone = id => !!(store.hw||{})[id];',
    'const hwInApp = h => !!(h && h.url && !/^https?:/.test(h.url));\nconst hwDone = id => { const h = (PROFILE.homework||[]).find(h=>h.id===id)||{}; return !!h.done || (hwInApp(h) ? !!(store.hwServer||{})[id] : !!(store.hw||{})[id]); };', optional=True)
rep("""              : '<button class="donebtn" data-hw="'+esc(h.id)+'" aria-pressed="'+d+'">'+(d?'✓ Done':'Mark as done')+'</button>')+'</div></div>'; };""",
    """              : hwInApp(h) ? (d?'<span class="due">✓ Done</span>':'<span></span>') : '<button class="donebtn" data-hw="'+esc(h.id)+'" aria-pressed="'+d+'">'+(d?'✓ Done':'Mark as done')+'</button>')+'</div></div>'; };""", optional=True)
# same, English page with an "archived" homework list (Inna, Nov 2026)
rep('const hwDone = id => !!(store.hw||{})[id] || (PROFILE.homework||[]).some(h=>h.id===id && h.archived);',
    'const hwInApp = h => !!(h && h.url && !/^https?:/.test(h.url));\nconst hwDone = id => { const h = (PROFILE.homework||[]).find(h=>h.id===id)||{}; return !!h.done || !!h.archived || (hwInApp(h) ? !!(store.hwServer||{})[id] : !!(store.hw||{})[id]); };', optional=True)
rep("""      '<button class="donebtn" data-hw="'+esc(h.id)+'" aria-pressed="'+d+'">'+(d?'✓ Done':'Mark as done')+'</button></div></div>'; }).join("");""",
    """      (hwInApp(h) ? (d?'<span class="due">✓ Done</span>':'<span></span>') : '<button class="donebtn" data-hw="'+esc(h.id)+'" aria-pressed="'+d+'">'+(d?'✓ Done':'Mark as done')+'</button>')+'</div></div>'; }).join("");""", optional=True)
rep('const past = (PROFILE.homework || []).filter(h=>h.archived), hw = (PROFILE.homework || []).filter(h=>!h.archived)',
    'const past = (PROFILE.homework || []).filter(h=>h.archived||h.done), hw = (PROFILE.homework || []).filter(h=>!(h.archived||h.done))', optional=True)
# lesson time changed for one week: profile.lessons entries may carry {from, until}
if "!inRange(l, iso)" not in s:  # newer template (Jane Munich) already handles from/until
  rep('      if(new Date(d).getUTCDay()===wd && start + 60*6e4 > now){ if(!best || start < best.start) best = {start, day:k, l}; break; }',
    '      const iso = new Date(d).toISOString().slice(0,10);\n      if((l.from && iso < l.from) || (l.until && iso > l.until)) continue; /* one-week changes: {from, until} */\n      if(new Date(d).getUTCDay()===wd && start + 60*6e4 > now){ if(!best || start < best.start) best = {start, day:k, l}; break; }', optional=True)
rep('  $("sched").innerHTML = les.map(l=>\'<div><b>\'+esc(l.day)+\'</b><span>\'+esc(l.time)+\'</span></div>\').join("")+',
    '  const tISO = new Date(Date.now() + tzOff(P.tzName)*36e5).toISOString().slice(0,10), seenL = {};\n  const oneOff = les.filter(l=>l.from && l.from===l.until && l.until >= tISO);\n  const regular = les.filter(l=>!(l.from && l.from===l.until) && !(l.until && l.until < tISO) && !seenL[l.day+l.time] && (seenL[l.day+l.time]=1));\n  $("sched").innerHTML = oneOff.map(l=>\'<div><b>\'+esc(new Date(l.from+"T12:00:00Z").toLocaleDateString("en-GB",{weekday:"long",day:"numeric",month:"short",timeZone:"UTC"}))+\'</b><span><b>\'+esc(l.time)+\'</b> · new time</span></div>\').join("")+\n    regular.map(l=>\'<div><b>\'+esc(l.day)+\'</b><span>\'+esc(l.time)+\'</span></div>\').join("")+', optional=True)
rep('  $("schedPh").hidden = true; $("zoomLink2").href = P.zoom || "#"; $("zoomLink2").hidden = !P.zoom;',
    '  $("schedPh").hidden = true; $("zoomLink2").href = P.zoom || "#"; $("zoomLink2").hidden = !P.zoom;\n  try{ window.__payUI && __payUI(P); }catch(e){}', optional=True)
# 4b) only call the package "paid" when it is
rep("<b>Оплачен пакет: '+K.size+' уроков</b>'", "<b>'+(K.paid ? 'Оплачен пакет: ' : 'Пакет: ')+K.size+' уроков</b>'", optional=True)
# 4c) Progress tab: look back at past weeks + week summary
rep("function renderProgress(){\n  const t = today(), wd = (new Date(t*DAY).getUTCDay()+6)%7, mon = t - wd;",
    "var progWeek = 0;\nfunction renderProgress(){\n  const t = today(), wd = (new Date(t*DAY).getUTCDay()+6)%7, mon = t - wd - 7*progWeek;", optional=True)
rep('  $("tcount").textContent = n+" из 7 дней";',
    '  $("tcount").textContent = n+" из 7 дней";\n  try{ window.__progWeek && __progWeek(mon, t); }catch(e){}', optional=True)
# 4d) Diary: "My pages" list under a toggle
rep("""Первая запись — сегодня?</p>';\n  }""",
    """Первая запись — сегодня?</p>';\n    try{ window.__pagesToggle && __pagesToggle(p.length); }catch(e){}\n  }""", optional=True)
# 5) page scripts wait for the saved progress to load
rep('  $("tcount").textContent = n+" of 7 days";',
    '  $("tcount").textContent = n+" of 7 days";\n  try{ window.__progWeek && __progWeek(mon, t); }catch(e){}', optional=True)
EN = '" of 7 days"' in s   # English-interface page
n = s.count("<script>")
s = s.replace("<script>", '<script type="text/plain" data-boot>')
if n not in (1, 2, 3): raise SystemExit(f"expected 1-3 page scripts, found {n}")

BOOT = r'''
<style>
.bootmsg{position:fixed;inset:0;display:grid;place-items:center;background:#F6F1E7;z-index:99;font:500 16px/1.5 Raleway,system-ui,sans-serif;color:#231815;text-align:center;padding:24px}
.syncnote{position:fixed;left:50%;transform:translateX(-50%);top:max(8px,env(safe-area-inset-top));background:#231815;color:#F6F1E7;font:600 13px Raleway,system-ui,sans-serif;padding:6px 12px;border-radius:99px;z-index:98}
html,body{overflow-x:clip}
.paybar{flex-wrap:wrap}
.payrow{flex-basis:100%;display:flex;gap:10px;margin-top:12px}
.payrow > a,.payrow > button{flex:1 1 0;min-width:0;display:flex;align-items:center;justify-content:center;text-align:center;border-radius:999px;padding:12px 10px;font-family:var(--caps);font-size:.75rem;letter-spacing:.14em;text-transform:uppercase;font-weight:700;text-decoration:none;border:1.5px solid var(--brown);cursor:pointer;line-height:1.2;width:auto}
.payrow .pr-pay{background:var(--brown);color:var(--on-brown)}
.payrow .pr-paid{background:transparent;color:var(--brown)}
.prognav{display:flex;align-items:center;justify-content:space-between;margin:0 0 10px}
.prognav span{font-weight:600}
.prognav button{border:1px solid var(--line);background:var(--card);color:inherit;border-radius:999px;width:38px;height:38px;font-size:1.2rem;cursor:pointer}
.prognav button:disabled{opacity:.3}
.progsum{margin:10px 0 0;font-size:.9rem;color:var(--muted)}
.ptoggle{cursor:pointer;user-select:none}
.payrow .paydone{font-weight:600;font-size:.9rem;color:var(--muted)}
</style>
<div class="bootmsg" id="bootmsg">Загружаю…</div>
<script>
(function(){
  var API = "https://nrnjubhnpaicuokidnjl.supabase.co/functions/v1/app";
  function tgPost(type){ try{ if (window.TelegramWebviewProxy) TelegramWebviewProxy.postEvent(type, "{}"); else if (window.parent !== window) window.parent.postMessage(JSON.stringify({eventType:type, eventData:{}}), "*"); }catch(e){} }
  tgPost("web_app_ready"); tgPost("web_app_expand");

  var EN = __EN__; // English-interface page
  var preview = /[?&]preview=1/.test(location.search), AUTH = null;
  var h = new URLSearchParams(location.hash.slice(1)), q = new URLSearchParams(location.search), init = h.get("tgWebAppData"), k = h.get("k") || q.get("k");
  if (preview && k) init = null; // teacher preview: always show the student in the link
  if (init){ try{ sessionStorage.setItem("tgInit", init); }catch(e){} AUTH = "tg " + init; }
  else if (!(preview && k)) { try{ var si = sessionStorage.getItem("tgInit"); if (si) AUTH = "tg " + si; }catch(e){} }
  if (!AUTH && k){ if (!preview){ try{ localStorage.setItem("myKey", k); }catch(e){} } AUTH = "key " + k; }
  if (!AUTH){ try{ var sk = localStorage.getItem("myKey"); if (sk) AUTH = "key " + sk; }catch(e){} }

  // ---- saving to the server (debounced; retried on hide and every 30 s) ----
  var pending = {}, timers = {};
  function flush(key){
    var body = pending[key]; if (body == null || !AUTH || preview) return;
    fetch(API + "/state", { method: "POST", keepalive: body.length < 60000,
      headers: { "x-auth": AUTH, "content-type": "application/json" },
      body: '{"key":' + JSON.stringify(key) + ',"data":' + body + '}' })
      .then(function(r){ if (r.ok && pending[key] === body) delete pending[key]; }).catch(function(){});
  }
  window.__sync = function(key, data){
    if (preview || !AUTH) return;
    pending[key] = JSON.stringify(data); clearTimeout(timers[key]);
    timers[key] = setTimeout(function(){ flush(key); }, 800);
  };
  document.addEventListener("visibilitychange", function(){ if (document.visibilityState === "hidden") Object.keys(pending).forEach(flush); });
  setInterval(function(){ Object.keys(pending).forEach(flush); }, 30000);

  // ---- payment row: [Оплатить] [Я оплатила] under the payment text ----
  function todayIn(tz){ try{ return new Intl.DateTimeFormat("en-CA",{timeZone:tz||"Europe/Moscow"}).format(new Date()); }catch(e){ return new Date().toISOString().slice(0,10); } }
  window.__payUI = function(P){
    var paidNow = P.paidClaimed && P.paidClaimed === todayIn(P.tzName);
    [["payBar", true], ["planPay", false]].forEach(function(x){
      var el = document.getElementById(x[0]); if (!el || el.hidden) return;
      if (x[1] && el.classList.contains("pkgbar") && !el.querySelector(":scope > a, .paydue a")) return; // package bar with a Pay link (payment due) gets the buttons too
      var old = el.querySelector(".payrow"); if (old) old.remove();
      if (!P.nextPayment && !paidNow) return;
      if (x[1] && P.package){
        // bold line = the package, small line = the payment date
        var tb = el.querySelector(".t b"), ts = el.querySelector(".t span");
        if (tb && ts){ var dateLine = tb.textContent; tb.textContent = P.package; ts.textContent = dateLine; }
      }
      var link = x[1] ? el.querySelector(":scope > a, .paydue a") : el.querySelector("a.btn");
      var row = document.createElement("div"); row.className = "payrow";
      if (paidNow){
        if (link) link.remove();
        row.innerHTML = '<span class="paydone">' + (EN ? "Payment noted ✓ Stacy will check it." : "Оплата отмечена ✓ Stacy проверит.") + '</span>'; el.appendChild(row); return;
      }
      if (link){ link.textContent = EN ? "Pay" : "Оплатить"; link.className = "pr-pay"; row.appendChild(link); }
      var b = document.createElement("button"); b.type = "button"; b.className = "pr-paid"; var PAID = P.paidBtn || (EN ? "I've paid" : "Я оплатила"); b.textContent = PAID;
      var armed = false;
      b.onclick = function(){
        if (preview){ b.textContent = EN ? "Preview" : "Предпросмотр"; return; }
        if (!armed){ armed = true; b.textContent = EN ? "Confirm?" : "Подтвердить?"; setTimeout(function(){ armed = false; b.textContent = PAID; }, 4000); return; }
        b.disabled = true; b.textContent = "…";
        fetch(API + "/paid", { method: "POST", headers: { "x-auth": AUTH } }).then(function(r){ if (!r.ok) throw 0; return r.json(); })
          .then(function(j){ Object.assign(PROFILE, j.profile || {}); try{ renderProfile(); }catch(e){} })
          .catch(function(){ b.disabled = false; b.textContent = EN ? "Try again" : "Ещё раз"; });
      };
      row.appendChild(b); el.appendChild(row);
    });
  };

  // ---- Progress: week navigation + what she did that week ----
  var MONTHS = EN ? ["January","February","March","April","May","June","July","August","September","October","November","December"] : ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"];
  window.__progWeek = function(mon, t){
    var days = document.getElementById("days"); if (!days) return;
    var nav = document.getElementById("progNav");
    if (!nav){
      nav = document.createElement("div"); nav.id = "progNav"; nav.className = "prognav";
      nav.innerHTML = '<button type="button" data-w="1" aria-label="' + (EN ? "Last week" : "Прошлая неделя") + '">‹</button><span></span><button type="button" data-w="-1" aria-label="' + (EN ? "Next week" : "Следующая неделя") + '">›</button>';
      days.parentNode.insertBefore(nav, days);
      nav.querySelectorAll("button").forEach(function(b){ b.onclick = function(){ progWeek = Math.max(0, progWeek + Number(b.dataset.w)); renderProgress(); }; });
    }
    var a = new Date(mon*DAY), b = new Date((mon+6)*DAY);
    nav.querySelector("span").textContent = progWeek === 0 ? (EN ? "This week" : "Эта неделя") :
      (a.getUTCMonth() === b.getUTCMonth() ? a.getUTCDate() + "–" + b.getUTCDate() + " " + MONTHS[b.getUTCMonth()]
        : a.getUTCDate() + " " + MONTHS[a.getUTCMonth()] + " – " + b.getUTCDate() + " " + MONTHS[b.getUTCMonth()]);
    nav.querySelector('[data-w="-1"]').disabled = progWeek === 0;
    var sum = document.getElementById("progSum");
    if (!sum){ sum = document.createElement("p"); sum.id = "progSum"; sum.className = "progsum"; days.parentNode.insertBefore(sum, days.nextSibling); }
    var act = (store && store.act) || {}, parts = [];
    LOGS.forEach(function(L){ var c = 0; for (var d = mon; d < mon + 7; d++) if ((act[d] || []).indexOf(L[0]) >= 0) c++; if (c) parts.push(L[1] + ": " + c + (EN ? (c === 1 ? " day" : " days") : " дн.")); });
    sum.textContent = parts.length ? parts.join(" · ") : (progWeek === 0 ? "" : (EN ? "Nothing ticked this week" : "На этой неделе ничего не отмечено"));
    var logs = document.getElementById("logs"); if (logs) logs.style.display = progWeek === 0 ? "" : "none";
  };
  // ---- Diary: "My pages" under a toggle ----
  var pagesOpen = false;
  window.__pagesToggle = function(n){
    var list = document.getElementById("dPages"); if (!list) return;
    var h = list.previousElementSibling; if (!h || h.tagName !== "H3") return;
    h.classList.add("ptoggle"); h.setAttribute("role", "button"); h.setAttribute("aria-expanded", String(pagesOpen));
    h.textContent = "My pages" + (n ? " (" + n + ")" : "") + (pagesOpen ? " ▴" : " ▾");
    list.hidden = !pagesOpen;
    h.onclick = function(){ pagesOpen = !pagesOpen; window.__pagesToggle(n); };
  };

  document.addEventListener("click", function(e){
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null; if (!a) return;
    var u; try{ u = new URL(a.getAttribute("href"), location.href.split("#")[0].split("?")[0]); }catch(_){ return; }
    if (u.origin === location.origin && /\/hw[\w-]*\/$/.test(u.pathname)){ e.preventDefault(); if (!(preview && k) && !/(^#|&)(tgWebAppData|k)=/.test(u.hash) && typeof AUTH === "string" && AUTH){ /* the link lost its login (storage blocked on this device): add it from this page */ u.hash = AUTH.indexOf("tg ") === 0 ? "tgWebAppData=" + encodeURIComponent(AUTH.slice(3)) : "k=" + encodeURIComponent(AUTH.slice(4)); } location.href = u.href + (preview && k ? "?preview=1&k=" + k : ""); }
  }, true);

  function note(t){ var n = document.createElement("div"); n.className = "syncnote"; n.textContent = t; document.body.appendChild(n); }
  function run(hadServerCards){
    document.querySelectorAll('script[type="text/plain"][data-boot]').forEach(function(sc){
      var n = document.createElement("script"); n.text = sc.textContent; document.body.appendChild(n);
    });
    var m = document.getElementById("bootmsg"); if (m) m.remove();
    if (preview) note(EN ? "Preview: changes are not saved" : "Предпросмотр: изменения не сохраняются");
    try{
      if (!preview && AUTH){
        __sync("cards_meta", { cap: typeof DAILY_CAP !== "undefined" ? DAILY_CAP : 12, words: ALL,
          topics: TOPICS.map(function(t){ return { name: t.name, words: t.words }; }) });
        if (!hadServerCards && store && store.s && Object.keys(store.s).length) __sync("cards", store);
      }
    }catch(e){}
  }

  if (!AUTH){ document.getElementById("bootmsg").textContent = EN ? "Open this page with your personal link from Stacy 🙂" : "Открой эту страницу по личной ссылке от Stacy 🙂"; return; }
  var done = false, timer = setTimeout(function(){ if (!done){ done = true; run(false); note(EN ? "No connection — your progress will save when the internet is back" : "Нет связи — прогресс сохранится, когда интернет вернётся"); } }, 9000);
  fetch(API + "/state", { headers: { "x-auth": AUTH } })
    .then(function(r){ if (r.status === 401) throw "auth"; if (!r.ok) throw "net"; return r.json(); })
    .then(function(j){
      if (done) return; done = true; clearTimeout(timer);
      window.__STATE = j.state || {}; window.__PROFILE = j.profile || {};
      run(!!(j.state && j.state.cards));
    })
    .catch(function(e){
      if (done) return; done = true; clearTimeout(timer);
      if (e === "auth"){ document.getElementById("bootmsg").textContent = EN ? "I don't recognise this link. Ask Stacy for your personal link 🙂" : "Не узнаю эту ссылку. Попроси у Stacy личную ссылку 🙂"; return; }
      run(false); note(EN ? "No connection — your progress will save when the internet is back" : "Нет связи — прогресс сохранится, когда интернет вернётся");
    });
})();
</script>
'''
i = s.index('<script type="text/plain" data-boot>')
s = s[:i] + BOOT.replace("__EN__", "true" if EN else "false") + s[i:]
if EN: s = s.replace('id="bootmsg">Загружаю…', 'id="bootmsg">Loading…')
# 6) homework in the app opens in the SAME window and carries the login (Nov 17, 2026: target=_blank inside
#    Telegram could leave the mini-app, so answers saved only on the phone — Inna's hw6). Old artifact links keep _blank.
import re as _re
HWHREF = ('const hwHref = h => { if(!hwInApp(h)) return h.url; let a=""; try{ const t=sessionStorage.getItem("tgInit"); '
          'if(t) a="tgWebAppData="+encodeURIComponent(t); else { const k=localStorage.getItem("myKey"); if(k) a="k="+encodeURIComponent(k); } }catch(e){} return h.url+(a?"#"+a:""); };')
INAPP = "const hwInApp = h => !!(h && h.url && !/^https?:/.test(h.url));"
s, n = _re.subn(r"""'<a class="open" href="'\+esc\(h\.url\)\+'" target="_blank" rel="noopener">([^<]+)</a>'""",
                lambda m: """'<a class="open" href="'+esc(hwHref(h))+'"'+(hwInApp(h)?'':' target="_blank" rel="noopener"')+'>""" + m.group(1) + """</a>'""", s)
if n and "const hwHref" not in s:
    s = s.replace(INAPP, INAPP + "\n" + HWHREF, 1) if INAPP in s else s.replace("function renderHomework", INAPP + "\n" + HWHREF + "\nfunction renderHomework", 1)
if "esc(h.url)+'\" target=\"_blank\"" in s: print("WARNING: a homework link still opens in a new window — check it")
# 7) shared "new cards first" rule (Nov 29, 2026): cards with META.added in the last 14 days come first, box says so
open(out, "w", encoding="utf-8").write(s)
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from new_cards_first import patch as _ncf
_ncf(out)
s = open(out, encoding="utf-8").read()
print("ok", len(s))
