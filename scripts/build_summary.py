import pandas as pd, numpy as np, datetime as dt
p='/root/.claude/uploads/beba6b2f-f7fb-5a85-bb54-b5091e0673bf/d54f821d-o_mykiss_cth_all_event_types_August_19_2026.xlsx'
df=pd.read_excel(p, sheet_name=0, header=3).dropna(how='all')
df=df[df['Tag Code'].notna()].copy()
df['dt']=pd.to_datetime(df['Event Date MMDDYYYY'], errors='coerce')
df['evsite']=df['Event Site Name'].str.split(' - ').str[0].str.strip()
df['ry']=pd.to_numeric(df['Release Year YYYY'],errors='coerce'); df['ev']=df['Event Type Name']
df['relc']=df['Release Site Name'].str.split(' - ').str[0].str.strip()
NM={'OKV':'Vaseux Creek','OKI':'Inkaneep Creek','OKS':'Shingle Creek','OKW':'Shuttleworth Creek',
 'OKC':'Okanagan R. @ VDS-3','OKM':'McIntyre Dam','OKP':'Penticton Channel','OKD':'Penticton Dam',
 'SKA':'Skaha Dam ladder','ZSL':'Zosel Dam','OSOYOL':'Osoyoos Lake','VASEUX':'Vaseux Creek',
 'INKANC':'Inkaneep Creek','SHINGC':'Shingle Creek','SHUTTC':'Shuttleworth Creek','SHATFD':'Shatford Creek',
 'RRJ':'Rocky Reach Dam','BCC':'Bonneville (corner collector)','B2J':'Bonneville Dam','MCJ':'McNary Dam',
 'JDJ':'John Day Dam','PD5':'Columbia estuary (rkm 62)','TWX':'Columbia estuary (towed array)',
 'WEA':'Wells Dam adult ladder','ESANIS':'East Sand Island','BADGEI':'Badger Island','LMILIS':'Little Miller Island',
 'JOH':'Johnson Creek','PAT':'Pattit Creek','NMC':'Ninemile Creek','CLWH':'Clearwater Hatchery'}
nm=lambda c:NM.get(c,c); esc=lambda s:str(s).replace('&','&amp;').replace('<','&lt;')
OKAN={'OKV','OKI','OKS','OKW','OKC','OKM','OKP','OKD','SKA','ZSL','OSOYOL','VASEUX','INKANC','SHINGC','SHUTTC','SHATFD'}
PRED={'ESANIS','BADGEI','LMILIS'}; DOWN={'RRJ','BCC','B2J','MCJ','JDJ','PD5','TWX'}; STRAY={'JOH','PAT','NMC','CLWH'}; RET={'WEA'}; OUT=DOWN|PRED|STRAY|RET
d=df[df['Tag Code'].isin(df[df.ry>=2019]['Tag Code'])].copy()
NF=d['Tag Code'].nunique(); NEV=len(d)

def fate(sub):
    sub=sub.sort_values('dt'); S=set(sub.evsite); rec=sub[sub.ev=='Recovery']; ret=bool(S&RET)
    lv=sub[sub.evsite.isin(DOWN|STRAY|PRED)]
    if len(lv) and len(sub[(sub.dt>lv.dt.max())&(sub.evsite.isin(OKAN))]): ret=True
    if ret: return 'return'
    if len(rec): return 'pred' if rec.iloc[-1].evsite in PRED else ('rec_in' if rec.iloc[-1].evsite in OKAN else 'rec_oth')
    if S&OUT: return 'left'
    if len(sub[sub.ev!='Mark'])==0: return 'marked'
    return 'inbasin'
F={t:fate(s) for t,s in d.groupby('Tag Code')}
cnt=pd.Series(F).value_counts().to_dict()
n_marked=cnt.get('marked',0); n_in=cnt.get('inbasin',0)+cnt.get('rec_in',0); n_left=cnt.get('left',0); n_pred=cnt.get('pred',0); n_ret=cnt.get('return',0)
n_leftgrp=n_left+n_pred+n_ret+cnt.get('rec_oth',0)

# ---- Chart: fate of cohort ----
def bar(segs, W=820, H=54, y=8):
    tot=sum(s[0] for s in segs); x=0; out=[f'<svg viewBox="0 0 {W} {H}" width="100%">']
    for val,col,lab in segs:
        w=val/tot*W
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{max(0.6,w-2):.1f}" height="26" rx="4" fill="{col}"><title>{lab}: {val}</title></rect>')
        if w>60: out.append(f'<text x="{x+w/2:.0f}" y="{y+17}" text-anchor="middle" font-size="12" fill="#fff" font-weight="600">{val:,}</text>')
        x+=w
    out.append('</svg>'); return ''.join(out)
fateTop=bar([(n_marked,'#9aa3a8','Never re-detected'),(n_in,'#2a78d6','In-basin only'),(n_leftgrp,'#eb6834','Left the basin')])
fateZoom=bar([(n_left,'#c98a5a','Left, no return detected'),(n_pred,'#9E2B25','Predation mortality'),(n_ret,'#1E6B3A','Confirmed return')])

# ---- Chart: tributary timing ----
C={'OKI':'#2a78d6','OKV':'#eb6834','OKS':'#1baf7a','OKW':'#8a5cd0'}; Ct={'OKI':'#cde2fb','OKV':'#fbd9c9','OKS':'#c3ead9','OKW':'#e3d7f5'}
DAY0,DAY1=1,320; xo=lambda v,x0,w:x0+(v-DAY0)/(DAY1-DAY0)*w
tim={}
for s in ['OKI','OKV','OKS','OKW']:
    o=d[(d.evsite==s)&(d.ev=='Observation')].groupby('Tag Code').dt.min()
    if len(o):
        doy=o.dt.dayofyear; tim[s]=dict(n=int(o.nunique()),med=int(doy.median()),dots=sorted(doy.tolist()),p10=int(np.percentile(doy,10)),p90=int(np.percentile(doy,90)))
order=sorted(tim,key=lambda s:tim[s]['med'])
AW=860; ax0=150; aw=AW-ax0-176; rowh=58; AH=54+len(order)*rowh
d2s=lambda x:(dt.date(2024,1,1)+dt.timedelta(days=int(x)-1)).strftime('%b %d')
sa=[f'<svg viewBox="0 0 {AW} {AH}" width="100%" role="img">']
for mo in range(1,12):
    dd=(dt.date(2024,mo,1)-dt.date(2024,1,1)).days+1
    if dd>DAY1:continue
    x=xo(dd,ax0,aw); sa.append(f'<line x1="{x:.0f}" y1="28" x2="{x:.0f}" y2="{34+len(order)*rowh-24}" stroke="#e6e5e1"/>')
    sa.append(f'<text x="{x:.0f}" y="24" font-size="11" fill="#52514e">{dt.date(2024,mo,1):%b}</text>')
for i,s in enumerate(order):
    t=tim[s]; y=40+i*rowh+14; x1=xo(t['p10'],ax0,aw);x2=xo(t['p90'],ax0,aw);xm=xo(t['med'],ax0,aw)
    sa.append(f'<text x="{ax0-12}" y="{y+4}" text-anchor="end" font-size="13" font-weight="600" fill="#0b0b0b">{nm(s)}</text>')
    sa.append(f'<rect x="{x1:.0f}" y="{y-9}" width="{max(2,x2-x1):.0f}" height="18" rx="6" fill="{Ct[s]}"/>')
    for dv in t['dots']: sa.append(f'<circle cx="{xo(dv,ax0,aw):.1f}" cy="{y}" r="3" fill="{C[s]}" fill-opacity="0.5"/>')
    sa.append(f'<circle cx="{xm:.0f}" cy="{y}" r="6" fill="{C[s]}" stroke="#fcfcfb" stroke-width="2"/>')
    sa.append(f'<text x="{AW-8}" y="{y+4}" text-anchor="end" font-size="11" fill="#52514e">n={t["n"]} · median {d2s(t["med"])}</text>')
sa.append('</svg>'); chartTim=''.join(sa)

# ---- Chart: site x year heatmap (observations, unique fish) ----
years=sorted([int(y) for y in d.dt.dt.year.dropna().unique()])
so=['OKD','OKP','OKS','OKW','OKC','OKM','OKV','OKI','SKA','ZSL','RRJ','WEA']
so=[s for s in so if ((d.evsite==s)&(d.ev=='Observation')).any()]
heat={s:{y:int(d[(d.evsite==s)&(d.ev=='Observation')&(d.dt.dt.year==y)]['Tag Code'].nunique()) for y in years} for s in so}
hmax=max(v for s in heat for v in heat[s].values())
def rmp(v):
    if v==0:return '#f4f3f0'
    st=['#cde2fb','#9ec5f4','#6da7ec','#3987e5','#256abf','#184f95','#0d366b']; return st[min(6,int(round(v/hmax*6)))]
BW=860; bx0=190; cw=(BW-bx0-20)/len(years); ch=24; BH=60+len(so)*ch
sb=[f'<svg viewBox="0 0 {BW} {BH}" width="100%" role="img">']
for j,y in enumerate(years): sb.append(f'<text x="{bx0+j*cw+cw/2:.0f}" y="32" text-anchor="middle" font-size="11" fill="#52514e">{y}</text>')
for i,s in enumerate(so):
    sb.append(f'<text x="{bx0-10}" y="{40+i*ch+ch/2+4:.0f}" text-anchor="end" font-size="11.5" fill="#0b0b0b">{nm(s)}</text>')
    for j,y in enumerate(years):
        v=heat[s][y]; xx=bx0+j*cw; yy=40+i*ch; tc='#fff' if v>hmax*0.45 else '#0b0b0b'
        sb.append(f'<rect x="{xx+1:.0f}" y="{yy+1:.0f}" width="{cw-2:.0f}" height="{ch-2:.0f}" rx="3" fill="{rmp(v)}"><title>{nm(s)} {y}: {v}</title></rect>')
        if v>0: sb.append(f'<text x="{xx+cw/2:.0f}" y="{yy+ch/2+4:.0f}" text-anchor="middle" font-size="10.5" fill="{tc}">{v}</text>')
sb.append('</svg>'); chartHeat=''.join(sb)

# ---- narratives ----
def collapse(tag):
    j=d[d['Tag Code']==tag].sort_values('dt').copy() if tag in set(d['Tag Code']) else df[df['Tag Code']==tag].sort_values('dt').copy()
    j['blk']=((j.evsite!=j.evsite.shift())|(j.ev!=j.ev.shift())).cumsum(); out=[]
    for _,g in j.groupby('blk'): out.append((g.evsite.iloc[0],g.ev.iloc[0],g.dt.min(),g.dt.max(),len(g)))
    return j.iloc[0],out
def stops(stops,zonefn=True):
    o=[]
    for site,ev,a,b,h in stops:
        when=f"{a:%b %d, %Y}"+(f"–{b:%b %d}" if (b-a).days>=1 else "")
        tag=f' <span class="ev">{ev}</span>' if ev!='Observation' else ''
        o.append(f'<li><span class="sd"></span><b>{esc(nm(site))}</b>{tag} <span class="wh">{when}</span></li>')
    return '\n'.join(o)
r0,rstops=collapse('3DD.003D53EC37')
p0,pstops=collapse('3DD.0077CDB9CD')

HTML=f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Okanagan Steelhead — PIT Detection Summary (2019+)</title><style>
:root{{--s:#fcfcfb;--card:#fff;--ink:#0b0b0b;--ink2:#52514e;--line:#e6e5e1;--nav:#1F3B57;--acc:#eb6834}}
*{{box-sizing:border-box}} html{{scroll-behavior:smooth}} body{{margin:0;background:var(--s);color:var(--ink);font:15px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}}
header.top{{background:var(--nav);color:#fff;padding:34px 26px}} header.top .in{{max-width:900px;margin:0 auto}} header.top h1{{margin:0 0 6px;font-size:26px}} header.top p{{margin:0;color:#c9d6df;font-size:14px}}
nav{{position:sticky;top:0;background:rgba(252,252,251,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--line);z-index:9}} nav .in{{max-width:900px;margin:0 auto;padding:10px 26px;display:flex;gap:16px;flex-wrap:wrap;font-size:13px}} nav a{{color:var(--nav);text-decoration:none;font-weight:600}} nav a:hover{{color:var(--acc)}}
.wrap{{max-width:900px;margin:0 auto;padding:8px 26px 70px}} section{{padding-top:30px}} h2{{font-size:20px;color:var(--nav);margin:24px 0 4px}} .note{{color:var(--ink2);font-size:14px;margin:0 0 14px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:12px;margin:14px 0}} .tile{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}} .tile .n{{font-size:24px;font-weight:700;color:var(--nav);line-height:1}} .tile .l{{font-size:12px;color:var(--ink2);margin-top:5px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px}} .legend{{font-size:12.5px;color:var(--ink2);margin:8px 0 0}}
.klist{{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--ink2);margin-top:8px}} .kk{{display:flex;align-items:center;gap:6px}} .sw{{width:12px;height:12px;border-radius:3px;display:inline-block}}
.story{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:12px;padding:16px 18px;margin-top:12px}} .story.win{{border-left-color:#1E6B3A}} .story.loss{{border-left-color:#9E2B25}}
.story ul{{list-style:none;padding:0;margin:10px 0 0}} .story li{{padding:5px 0;border-bottom:1px dashed var(--line);font-size:14px}} .story li:last-child{{border-bottom:none}} .sd{{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--acc);margin-right:9px}} .wh{{color:var(--ink2)}} .ev{{font-size:11px;background:#eef2f4;color:var(--nav);border-radius:4px;padding:1px 5px;margin-left:4px}}
.flag{{background:#fbf7f0;border:1px solid #ecdcc2;border-radius:12px;padding:14px 18px;margin-top:12px;font-size:13.5px;color:#5b4a2e}} .flag b{{color:#7a5a1e}}
.corr{{background:#f7eceb;border:1px solid #e3c6c3;border-radius:12px;padding:14px 18px;margin-top:12px;font-size:13.5px;color:#5b2e2b}} .corr b{{color:#9E2B25}}
table.gl{{width:100%;border-collapse:collapse;margin-top:10px;font-size:13.5px}} table.gl th,table.gl td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}} table.gl th{{background:#eef2f4;color:var(--nav)}} table.gl td:first-child{{font-weight:600;white-space:nowrap}}
.foot{{color:var(--ink2);font-size:12px;margin-top:34px;border-top:1px solid var(--line);padding-top:14px}}
</style></head><body>
<header class="top"><div class="in"><h1>Okanagan Steelhead — PIT Detection Summary</h1>
<p>Wild <i>O. mykiss</i> released 2019 onward and tracked through all PIT event types (mark, antenna, recapture, recovery). Source: PTAGIS complete tag history, all event types, 19 Aug 2026.</p></div></header>
<nav><div class="in"><a href="#overview">Overview</a><a href="#fate">Fate of the cohort</a><a href="#timing">Tributary timing</a><a href="#presence">Presence</a><a href="#out">Outmigration &amp; predation</a><a href="#home">The one that came home</a><a href="#methods">Methods &amp; glossary</a></div></nav>
<div class="wrap">

<section id="overview"><h2>Overview</h2>
<p class="note">What happened to {NF:,} wild fish tagged as juveniles in Okanagan creeks from 2019 on, across {NEV:,} recorded events.</p>
<div class="tiles">
<div class="tile"><div class="n">{NF:,}</div><div class="l">fish tagged (2019+)</div></div>
<div class="tile"><div class="n">{NEV:,}</div><div class="l">events tracked</div></div>
<div class="tile"><div class="n">{n_leftgrp}</div><div class="l">left the Okanagan</div></div>
<div class="tile"><div class="n" style="color:#9E2B25">{n_pred}</div><div class="l">predation mortalities</div></div>
<div class="tile"><div class="n" style="color:#1E6B3A">{n_ret}</div><div class="l">confirmed return</div></div>
</div>
<div class="corr"><b>Correction note.</b> An earlier draft (built from interrogation detections only) mislabelled outmigrating smolts as having &ldquo;returned to Canada&rdquo; and over-called them &ldquo;steelhead.&rdquo; Adding <b>recapture</b> and <b>recovery</b> events fixed this: fish that go downstream and are never seen again have <b>left</b>, and several were recovered dead on Columbia predation islands. Individual fish are not labelled steelhead vs rainbow — detections can&#39;t resolve that.</div>
</section>

<section id="fate"><h2>Fate of the {NF:,} tagged fish</h2>
<p class="note">Every fish falls into one outcome, based on its full event history.</p>
<div class="card">{fateTop}
<div class="klist"><span class="kk"><span class="sw" style="background:#9aa3a8"></span>Never re-detected ({n_marked:,})</span><span class="kk"><span class="sw" style="background:#2a78d6"></span>In-basin only ({n_in:,})</span><span class="kk"><span class="sw" style="background:#eb6834"></span>Left the basin ({n_leftgrp})</span></div>
<p class="legend" style="margin-top:14px"><b>Zooming into the {n_leftgrp} that left:</b></p>{fateZoom}
<div class="klist"><span class="kk"><span class="sw" style="background:#c98a5a"></span>Left, no return detected ({n_left})</span><span class="kk"><span class="sw" style="background:#9E2B25"></span>Predation mortality ({n_pred})</span><span class="kk"><span class="sw" style="background:#1E6B3A"></span>Confirmed return ({n_ret})</span></div>
<p class="legend" style="margin-top:12px">Most tagged fish are never re-detected or stay in-basin (recaptured/seen only in Okanagan creeks — consistent with resident rainbow <i>or</i> rearing juveniles). Only {n_leftgrp} were detected leaving; of those, {n_pred} were recovered dead on Columbia bird-predation islands and exactly {n_ret} completed the round trip home.</p></div>
</section>

<section id="timing"><h2>When steelhead were detected in each tributary</h2>
<p class="note">First antenna detection per fish at each creek, pooled 2019–2025. Dots are individual fish; large marker = median; bar spans the 10th–90th percentile.</p>
<div class="card">{chartTim}<p class="legend">Detections cluster in spring, with a scattered tail into fall. Shuttleworth (small n) is spread across the year and should be read cautiously.</p></div>
</section>

<section id="presence"><h2>Where and when — unique fish by site and year</h2>
<p class="note">Distinct fish detected at each site per year (antenna detections). Darker = more fish. Hover a cell.</p>
<div class="card">{chartHeat}<p class="legend">Presence concentrates in natal creeks and Okanagan arrays. Rocky Reach and the Wells adult ladder appear only as outmigration and, once, a return.</p></div>
</section>

<section id="out"><h2>Outmigration &amp; predation — the downstream story</h2>
<p class="note">Fish detected leaving the Okanagan on the Columbia juvenile route outmigrate in a tight <b>May–June</b> window. Their fate downstream is mostly unknown — except where a tag was later recovered.</p>
<div class="flag"><b>{n_pred} of the {n_leftgrp} that left were recovered dead on Columbia bird-predation islands</b> — East Sand Island, Badger Island, Little Miller Island — where PIT tags are scanned on tern, cormorant and pelican colonies. That is direct evidence of <b>avian predation of outmigrating smolts</b>, a major, well-documented Columbia mortality source. Combined with near-zero detected returns, it underlines how little of this population survives the seaward journey — a strong, fundable monitoring gap.</div>
</section>

<section id="home"><h2>The one that came home</h2>
<p class="note">A single fish in this dataset completed the full anadromous cycle and homed to its natal creek — reconstructed entirely from its own events.</p>
<div class="story win"><div><b>Tag {esc(r0['Tag Code'])}</b> · wild · tagged &amp; recaptured at {esc(nm(r0['relc']))}, {r0['dt']:%b %Y}.</div>
<ul>{stops(rstops)}</ul>
<p class="legend" style="margin-top:10px">Tagged as a juvenile in Vaseux Creek, it went to sea, climbed the <b>Wells Dam adult ladder in May 2024</b> on its way back, passed <b>Zosel Dam</b> in spring 2025, and returned to <b>Vaseux Creek</b> to spawn — natal homing, confirmed by detections alone.</p></div>
<p class="note" style="margin-top:22px">And one that shows the other, more common outcome:</p>
<div class="story loss"><div><b>Tag {esc(p0['Tag Code'])}</b> · wild · tagged at {esc(nm(p0['relc']))}, {p0['dt']:%b %Y}.</div>
<ul>{stops(pstops)}</ul>
<p class="legend" style="margin-top:10px">Outmigrated past Rocky Reach in June 2020; its tag was <b>recovered at East Sand Island</b> in the Columbia estuary in 2021 — eaten by birds. It never returned. This is the fish that an earlier, interrogation-only draft wrongly recorded as &ldquo;returned to Canada.&rdquo;</p></div>
</section>

<section id="methods"><h2>Methods &amp; glossary</h2>
<p class="note">Definitions, the four event types, and how each fate is decided.</p>
<h3 style="color:#1F3B57;font-size:15px;margin:14px 0 2px">Event types (why the recapture &amp; recovery events changed the answer)</h3>
<table class="gl"><tr><th>Event</th><th>Meaning</th></tr>
<tr><td>Mark</td><td>The fish was tagged and released (all as juveniles in natal creeks here).</td></tr>
<tr><td>Observation</td><td>Passive antenna detection at an interrogation array — the bulk of movement data.</td></tr>
<tr><td>Recapture</td><td>The fish was physically re-caught by people (mostly natal-creek sampling). Signals in-basin presence.</td></tr>
<tr><td>Recovery</td><td>A tag/carcass was recovered — a <b>terminal fate</b>. Missing from the earlier interrogation-only files, and decisive: e.g. a recovery on a predation island means the fish died there.</td></tr>
</table>
<h3 style="color:#1F3B57;font-size:15px;margin:16px 0 2px">Fate categories</h3>
<table class="gl"><tr><th>Fate</th><th>Rule</th></tr>
<tr><td>Confirmed return</td><td>Detected at the Wells adult ladder and/or back in a natal creek as an adult after leaving.</td></tr>
<tr><td>Predation mortality</td><td>Tag recovered on a Columbia bird-colony island (East Sand / Badger / Little Miller).</td></tr>
<tr><td>Left, no return</td><td>Detected outside the Okanagan (downstream/estuary/stray) but never detected returning.</td></tr>
<tr><td>In-basin only</td><td>Only ever detected/recaptured inside the Okanagan — resident <i>or</i> rearing juvenile (unresolved).</td></tr>
<tr><td>Never re-detected</td><td>Tagged, then no event of any type.</td></tr>
</table>
<h3 style="color:#1F3B57;font-size:15px;margin:16px 0 2px">Key terms</h3>
<table class="gl"><tr><th>Term</th><th>Definition &amp; why it matters</th></tr>
<tr><td>Steelhead vs rainbow</td><td>Same species (<i>O. mykiss</i>): anadromous (sea-run) vs resident. <b>Detections cannot assign this per fish</b> — needs otolith/fin-ray microchemistry, genetics, or scale ageing. So no fish here is labelled &ldquo;steelhead.&rdquo;</td></tr>
<tr><td>Outmigrant / smolt</td><td>A juvenile detected leaving toward the sea. Anadromous <i>behaviour</i>, not a confirmed adult steelhead.</td></tr>
<tr><td>Predation island</td><td>Columbia River bird colonies where researchers scan deposited PIT tags — a recovery there = the fish was eaten.</td></tr>
<tr><td>Cohort</td><td>All fish with release year ≥ 2019 ({NF:,} fish); their events run through mid-2026.</td></tr>
</table>
<div class="flag" style="margin-top:16px"><b>Provenance &amp; caveats.</b> PTAGIS &ldquo;cth all event types,&rdquo; 19 Aug 2026, release year ≥ 2019. &ldquo;Confirmed return&rdquo; is a floor — a fish that outmigrated undetected and returned without hitting the Wells ladder would look &ldquo;in-basin.&rdquo; Per-tributary samples are modest; steelhead-vs-rainbow and repeat spawning need scale / microchemistry / genetics.</div>
</section>

<p class="foot">Built for ONA steelhead study-design scoping. All figures recomputed from the raw PTAGIS all-event-types export; every fate category is reproducible from the event records.</p>
</div></body></html>"""
open('/home/claude/Okanagan_Steelhead_Summary.html','w').write(HTML)
print("built | fish",NF,"left",n_leftgrp,"pred",n_pred,"return",n_ret,"| return tag",r0['Tag Code'])
