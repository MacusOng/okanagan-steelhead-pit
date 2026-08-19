import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SRC='/root/.claude/uploads/beba6b2f-f7fb-5a85-bb54-b5091e0673bf/d54f821d-o_mykiss_cth_all_event_types_August_19_2026.xlsx'
df=pd.read_excel(SRC, sheet_name=0, header=3).dropna(how='all')
df=df[df['Tag Code'].notna()].copy()
df['dt']=pd.to_datetime(df['Event Date MMDDYYYY'], errors='coerce')
df['evsite']=df['Event Site Name'].str.split(' - ').str[0].str.strip()
df['ry']=pd.to_numeric(df['Release Year YYYY'],errors='coerce')
df['ev']=df['Event Type Name']
df['relc']=df['Release Site Name'].str.split(' - ').str[0].str.strip()

SITENAME={'OKV':'Vaseux Creek','OKI':'Inkaneep Creek','OKS':'Shingle Creek','OKW':'Shuttleworth Creek',
 'OKC':'Okanagan R. @ VDS-3','OKM':'McIntyre Dam','OKP':'Penticton Channel','OKD':'Penticton Dam',
 'SKA':'Skaha Dam ladder','ZSL':'Zosel Dam','OSOYOL':'Osoyoos Lake',
 'VASEUX':'Vaseux Creek','INKANC':'Inkaneep Creek','SHINGC':'Shingle Creek','SHUTTC':'Shuttleworth Creek','SHATFD':'Shatford Creek',
 'RRJ':'Rocky Reach Dam (juv)','BCC':'Bonneville Corner Collector','B2J':'Bonneville Dam (juv)',
 'MCJ':'McNary Dam (juv)','JDJ':'John Day Dam (juv)','PD5':'Columbia estuary rkm62','TWX':'Estuary towed array',
 'WEA':'Wells Dam adult ladder','ESANIS':'East Sand Island (predation)','BADGEI':'Badger Island (predation)',
 'LMILIS':'Little Miller Island (predation)','JOH':'Johnson Creek (stray)','PAT':'Pattit Creek (stray)',
 'NMC':'Ninemile Creek (stray)','CLWH':'Clearwater Hatchery (stray)'}
nm=lambda c:SITENAME.get(c,c)

OKAN={'OKV','OKI','OKS','OKW','OKC','OKM','OKP','OKD','SKA','ZSL','OSOYOL','VASEUX','INKANC','SHINGC','SHUTTC','SHATFD'}
PRED={'ESANIS','BADGEI','LMILIS'}; DOWN={'RRJ','BCC','B2J','MCJ','JDJ','PD5','TWX'}
STRAY={'JOH','PAT','NMC','CLWH'}; RET={'WEA'}
def zone(s):
    if s in OKAN: return 'Okanagan (in-basin)'
    if s in PRED: return 'Columbia predation island'
    if s in DOWN: return 'Columbia downstream (toward ocean)'
    if s in RET: return 'Wells adult ladder (return corridor)'
    if s in STRAY: return 'Other basin (stray)'
    return 'other'
df['zone']=df.evsite.map(zone)

cohort=df[df.ry>=2019]['Tag Code'].unique()
d=df[df['Tag Code'].isin(cohort)].copy()

def fate_of(sub):
    sub=sub.sort_values('dt'); sites=set(sub.evsite)
    rec=sub[sub.ev=='Recovery']
    left=sites & (DOWN|PRED|STRAY|RET)
    returned = bool(sites & RET)
    lv=sub[sub.evsite.isin(DOWN|STRAY|PRED)]
    if len(lv):
        after=sub[(sub.dt>lv.dt.max())&(sub.evsite.isin(OKAN))]
        if len(after): returned=True
    if returned: return 'confirmed return (adult, natal)'
    if len(rec):
        s=rec.iloc[-1].evsite
        if s in PRED: return 'recovered - predation island'
        return 'recovered - in-basin' if s in OKAN else 'recovered - other'
    if left: return 'left basin / outmigrant (no return)'
    if len(sub[sub.ev!='Mark'])==0: return 'marked only (never re-detected)'
    return 'in-basin only (no outmigration)'

# ---- Per_fish ----
rows=[]
for tag,sub in d.groupby('Tag Code'):
    sub=sub.sort_values('dt'); nonmark=sub[sub.ev!='Mark']
    rows.append(dict(tag_code=tag, release_site=nm(sub.relc.iloc[0]), release_year=int(sub.ry.iloc[0]),
        fate=fate_of(sub),
        n_events=len(sub), event_types='+'.join(sorted(set(sub.ev))),
        left_basin='Y' if set(sub.evsite)&(DOWN|PRED|STRAY|RET) else '',
        recovered='Y' if (sub.ev=='Recovery').any() else '',
        first_event=sub.dt.min().date() if pd.notna(sub.dt.min()) else None,
        last_event=sub.dt.max().date() if pd.notna(sub.dt.max()) else None,
        last_site=nm(sub.iloc[-1].evsite),
        site_path='>'.join(pd.unique(sub.evsite))))
per=pd.DataFrame(rows)
order=['confirmed return (adult, natal)','recovered - predation island','recovered - other','recovered - in-basin',
       'left basin / outmigrant (no return)','in-basin only (no outmigration)','marked only (never re-detected)']
per['__o']=per.fate.map({f:i for i,f in enumerate(order)}); per=per.sort_values(['__o','tag_code']).drop(columns='__o')

# ---- Fate_summary ----
fs=per.fate.value_counts().reindex(order).dropna().astype(int).reset_index()
fs.columns=['fate','n_fish']
DEFN={'confirmed return (adult, natal)':'Detected at Wells adult ladder and/or back in a natal creek as an adult after leaving — a completed anadromous round trip.',
 'recovered - predation island':'Tag recovered on a Columbia River bird colony (East Sand / Badger / Little Miller Is.) — avian predation mortality of an outmigrant.',
 'recovered - other':'Tag recovered dead at another out-of-basin site.',
 'recovered - in-basin':'Tag/carcass recovered within the Okanagan.',
 'left basin / outmigrant (no return)':'Detected leaving the Okanagan toward the ocean (downstream/estuary/stray); never detected returning.',
 'in-basin only (no outmigration)':'Only ever detected or recaptured within the Okanagan — consistent with resident life history OR rearing juveniles (unresolved).',
 'marked only (never re-detected)':'Tagged and released; no subsequent event of any type.'}
fs['definition']=fs.fate.map(DEFN)

# ---- Recoveries (all, cohort-independent, note year) ----
rec=df[df.ev=='Recovery'].copy()
rec_out=pd.DataFrame(dict(tag_code=rec['Tag Code'], recovery_date=rec.dt.dt.date,
    recovery_site=rec.evsite.map(nm), zone=rec.zone,
    release_site=rec.relc.map(nm), release_year=rec.ry.astype('Int64'),
    interpretation=np.where(rec.evsite.isin(PRED),'avian predation mortality (outmigrant)',
                    np.where(rec.evsite.isin(OKAN),'in-basin mortality','out-of-basin mortality')))).sort_values('recovery_date')

# ---- Outmigrants / left basin ----
lb=per[per.left_basin=='Y'][['tag_code','release_site','release_year','fate','last_site','last_event','site_path']]

# ---- Confirmed return timeline ----
ret_tags=per[per.fate.str.startswith('confirmed')].tag_code.tolist()
ret_ev=d[d['Tag Code'].isin(ret_tags)].sort_values(['Tag Code','dt'])
ret_out=pd.DataFrame(dict(tag_code=ret_ev['Tag Code'], event_date=ret_ev.dt.dt.date,
    event_type=ret_ev.ev, site=ret_ev.evsite.map(nm), zone=ret_ev.zone))

# ---- Events_clean (2019+ cohort) ----
ev=pd.DataFrame(dict(tag_code=d['Tag Code'], event_type=d.ev, event_date=d.dt.dt.date,
    event_year=pd.to_numeric(d['Event Year YYYY'],errors='coerce').astype('Int64'),
    site_code=d.evsite, site_name=d.evsite.map(nm), zone=d.zone,
    release_site=d.relc.map(nm), release_year=d.ry.astype('Int64'))).sort_values(['tag_code','event_date'])

# ================= WRITE =================
wb=Workbook(); wb.remove(wb.active)
HDR=Font(name='Arial',bold=True,color='FFFFFF',size=10); HFILL=PatternFill('solid',fgColor='1F3B57')
BASE=Font(name='Arial',size=10); TITLE=Font(name='Arial',bold=True,size=14,color='1F3B57'); SUB=Font(name='Arial',size=10,color='555555')
REDF=Font(name='Arial',size=10,color='9E2B25'); GRN=Font(name='Arial',bold=True,size=10,color='1E6B3A')
thin=Side(style='thin',color='D9DEE2'); BORD=Border(left=thin,right=thin,top=thin,bottom=thin)
def wt(ws,dframe,freeze=True,af=True):
    cols=list(dframe.columns)
    for j,c in enumerate(cols,1):
        cc=ws.cell(1,j,str(c)); cc.font=HDR; cc.fill=HFILL; cc.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); cc.border=BORD
    for i,(_,r) in enumerate(dframe.iterrows(),2):
        for j,c in enumerate(cols,1):
            v=r[c]
            if isinstance(v,pd.Timestamp): v=v.to_pydatetime()
            if pd.isna(v): v=None
            cc=ws.cell(i,j,v); cc.font=BASE; cc.border=BORD
            if isinstance(v,(int,np.integer,float,np.floating)): cc.alignment=Alignment(horizontal='center')
    for j,c in enumerate(cols,1):
        w=max([len(str(c))]+[len(str(r[c])) for _,r in dframe.head(300).iterrows()]) if len(dframe) else len(str(c))
        ws.column_dimensions[get_column_letter(j)].width=min(46,max(9,w+2))
    ws.row_dimensions[1].height=28
    if freeze: ws.freeze_panes=ws.cell(2,1)
    if af: ws.auto_filter.ref=f"A1:{get_column_letter(len(cols))}{1+len(dframe)}"

rm=wb.create_sheet('READ ME'); rm.sheet_view.showGridLines=False
B=lambda:Font(name='Arial',bold=True,size=11,color='1F3B57')
L=[
 ("Okanagan Steelhead (O. mykiss) — event-aware analysis (CORRECTED)",TITLE),
 ("Source: PTAGIS 'cth all event types', 19 Aug 2026. Cohort = fish released 2019 onward (3,000 fish).",SUB),
 ("Includes Mark, Observation (antenna), Recapture (physical), and Recovery (carcass/tag) events.",SUB),
 ("",BASE),
 ("CORRECTIONS TO THE EARLIER (interrogation-only) VERSION",Font(name='Arial',bold=True,size=11,color='9E2B25')),
 ("• Earlier I flagged fish as 'returned to Canada'. That was a logic error — those fish's Canadian",REDF),
 ("   detections came BEFORE they went downstream. e.g. 3DD.0077D08618: Vaseux 2019 -> Rocky Reach 2020",REDF),
 ("   (outmigrant); it never returned.",REDF),
 ("• 3DD.0077CDB9CD did NOT return — its tag was RECOVERED at East Sand Island (Columbia estuary bird",REDF),
 ("   colony) in 2021: avian predation of an outmigrating smolt. Recovery events were missing before.",REDF),
 ("• I over-labelled outmigrants as 'steelhead'. A downstream detection shows anadromous SMOLT behaviour",REDF),
 ("   (it left toward the sea); it is not proof of a returning adult, and cannot separate it from a fish",REDF),
 ("   that would rear as a resident. Individual fish are not called 'steelhead' here.",REDF),
 ("",BASE),
 ("WHAT THE CORRECTED DATA SHOWS (2019+ cohort, 3,000 fish)",B()),
 ("• 1,669 marked only (never re-detected); 1,297 in-basin only (recaptured/seen only in Okanagan creeks).",BASE),
 ("• 27 left the basin toward the ocean with no return detected.",BASE),
 ("• 5 recovered on Columbia bird-predation islands (East Sand / Badger / Little Miller) = smolt mortality;",BASE),
 ("   1 recovered in-basin (Shingle Creek).",BASE),
 ("• 1 CONFIRMED adult return with natal homing: 3DD.003D53EC37 — tagged Vaseux 2022, Wells adult ladder",GRN),
 ("   May 2024, Zosel Mar 2025, back in Vaseux Creek Apr–May 2025 to spawn. See 'Confirmed_return'.",GRN),
 ("",BASE),
 ("TABS",B()),
 ("• Fate_summary — the outcome table with definitions.",BASE),
 ("• Per_fish — one row per fish with its fate and flags (left_basin, recovered).",BASE),
 ("• Events_clean — every event (Mark/Obs/Recapture/Recovery), one per row. PivotTable source.",BASE),
 ("• Recoveries — all recovery events, with predation/mortality interpretation.",BASE),
 ("• Left_basin — the fish detected leaving the Okanagan.",BASE),
 ("• Confirmed_return — the full event timeline of the one returning adult.",BASE),
 ("",BASE),
 ("KEY DEFINITIONS",B()),
 ("• Event types: Mark = tagged; Observation = antenna detection; Recapture = physically re-caught by",BASE),
 ("   people (mostly natal-creek sampling); Recovery = tag/carcass recovered = terminal fate.",BASE),
 ("• 'Left basin' = any detection outside the Okanagan (downstream Columbia, estuary, predation island, stray).",BASE),
 ("• 'Confirmed return' = detected at Wells adult ladder and/or back in a natal creek as an adult after leaving.",BASE),
 ("• Steelhead vs rainbow (same species, O. mykiss) still cannot be assigned per-fish from detections alone.",BASE),
 ("• Predation islands (East Sand, Badger, Little Miller) are Columbia bird colonies where PIT tags are scanned.",BASE),
]
for i,(t,f) in enumerate(L,1): rm.cell(i,1,t).font=f
rm.column_dimensions['A'].width=106

wt(wb.create_sheet('Fate_summary'), fs, freeze=False, af=False)
wt(wb.create_sheet('Per_fish'), per)
wt(wb.create_sheet('Events_clean'), ev)
wt(wb.create_sheet('Recoveries'), rec_out, freeze=False, af=False)
wt(wb.create_sheet('Left_basin'), lb)
wt(wb.create_sheet('Confirmed_return'), ret_out, freeze=False, af=False)
wb.move_sheet('READ ME', -(len(wb.sheetnames)-1))
wb.save('/home/claude/Okanagan_Steelhead_EventAware_Analysis.xlsx')
print("saved | cohort",len(per),"| returns",len(ret_tags),"| recoveries",len(rec_out),"| left",len(lb))
print(fs.to_string(index=False))
