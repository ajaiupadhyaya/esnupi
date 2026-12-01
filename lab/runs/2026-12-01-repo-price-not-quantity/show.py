import json;R=json.load(open("results.json"))
def r(o):
    if isinstance(o,dict): return {k:r(v) for k,v in o.items()}
    if isinstance(o,list): return [r(v) for v in o]
    return round(o,2) if isinstance(o,float) else o
for k in ["desc","verdict_reserves","verdict_tga","brief_spec_reserve_level_and_dTGA","n_low_spells","n_low_weeks"]: print(k,r(R[k]))
for k,v in R["robustness"].items():
    print("--",k)
    for kk,vv in v.items():
        if isinstance(vv,dict): print("  ",kk,{a:r(b) for a,b in vv.items() if a in("bH","bL","ciH","ciL","diff","diff_p","n","nL","b","ci","n_low","reserves_low_only","tga_low_only","reserves","tga")})
        else: print("  ",kk,vv)
