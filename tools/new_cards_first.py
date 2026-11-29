"""Add the shared 'new cards first' rule to a student page (idempotent).
Cards whose META[w].added (YYYY-MM-DD) is within the last 14 days come first while unseen,
and the front Word cards box and the Today summary say how many new cards there are."""
import re, sys

MARK = "/* ===== NEW CARDS FIRST (shared) ===== */"

BLOCK = MARK + r"""
/* Cards with META[w].added (YYYY-MM-DD) in the last 14 days come first while unseen, and the cards box says so.
   Pages without any `added` dates fall back to their old FIRST / NEW_FIRST / PROFILE.newFirst list. */
const NEW_WINDOW = 14;
function newBatch(){
  const now = Date.now();
  const dated = ALL.filter(w => { const a = META[w] && META[w].added; return a && (now - Date.parse(a)) < NEW_WINDOW*DAY; });
  if(ALL.some(w => META[w] && META[w].added)) return dated;
  return [...new Set([].concat(typeof FIRST!=="undefined"?FIRST:[], typeof NEW_FIRST!=="undefined"?NEW_FIRST:[], (PROFILE.newFirst||[])))].filter(w=>CARDS[w]);
}
const newLeft = () => newBatch().filter(isNew);
function todayQueue(){
  const base = _todayQueueBase();
  const nf = newLeft();
  if(!nf.length) return base;
  const room = Math.max(0, DAILY_CAP - doneToday());
  return [...new Set(nf.concat(base))].slice(0, room);
}
function newNote(){
  try{
    const n = newLeft().length, ru = /[а-яё]/i.test((($("pcCards")||{}).textContent||"") + ((($("cardsSummary")||{}).textContent)||""));
    const txt = ru
      ? n+" "+(n%10===1&&n%100!==11 ? "новая карточка" : (n%10>=2&&n%10<=4&&(n%100<10||n%100>=20)) ? "новые карточки" : "новых карточек")+" с наших уроков — они идут первыми. Потренируй их сегодня и на этой неделе."
      : n+" new card"+(n>1?"s":"")+" from our lessons — "+(n>1?"they come":"it comes")+" first. Practise "+(n>1?"them":"it")+" today and this week.";
    ["pcCards","cardsSummary"].forEach(id=>{
      const el = $(id); if(!el) return;
      el.querySelectorAll(".newnote").forEach(x=>x.remove());
      if(!n) return;
      if(/\bnew\b[^.]{0,30}cards?|нов(ая|ые|ых)[^.]{0,30}карточ/i.test(el.textContent)) return;
      const sp = document.createElement(id==="pcCards" ? "span" : "p");
      sp.className = "newnote"; sp.textContent = "✨ " + txt;
      const go = el.querySelector(".go");
      if(id==="pcCards" && go) el.insertBefore(sp, go);
      else { const h = el.querySelector("h3"); if(h) h.insertAdjacentElement("afterend", sp); else el.appendChild(sp); }
    });
  }catch(e){}
}
"""

CSS = ".newnote{display:block;font-size:.84rem;font-weight:700;line-height:1.35;margin:.35rem 0 .45rem;text-transform:none;letter-spacing:0}"

def stmt_end(s, i):
    """index just after the ';' that ends the JS statement starting at i (skips quoted strings)."""
    q = None; depth = 0; k = i
    while k < len(s):
        c = s[k]
        if q:
            if c == "\\": k += 2; continue
            if c == q: q = None
        elif c in "'\"`": q = c
        elif c in "([{": depth += 1
        elif c in ")]}": depth -= 1
        elif c == ";" and depth == 0: return k + 1
        k += 1
    raise ValueError("no end")

def patch(p, added=None):
    s = open(p, encoding="utf-8").read()
    if MARK not in s:
        assert s.count("function todayQueue(){") == 1
        s = s.replace("function todayQueue(){", BLOCK + "function _todayQueueBase(){", 1)
        for marker in ['$("pcCards").innerHTML', '$("cardsSummary").innerHTML']:
            i = s.index(marker); e = stmt_end(s, i)
            s = s[:e] + " newNote();" + s[e:]
        s = s.replace("</style>", CSS + "\n</style>", 1)
    if added:
        date, words = added
        mi = s.index("const META = {"); me = s.index("\n};", mi)
        meta = s[mi:me]
        for w in words:
            pat = re.compile(r'^(%s:\{)(?!"added")' % re.escape('"%s"' % w.replace('"', '\\"')), re.M)
            meta, n = pat.subn(r'\1"added": "%s", ' % date, meta, count=1)
            if n == 0 and ('"%s":{"added"' % w) not in meta:
                raise SystemExit("META entry not found: " + w)
        s = s[:mi] + meta + s[me:]
    open(p, "w", encoding="utf-8").write(s)

if __name__ == "__main__":
    patch(sys.argv[1])
