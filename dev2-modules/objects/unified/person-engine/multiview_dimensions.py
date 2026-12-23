import json,sys
from pathlib import Path

def compare(data):
    result={}
    for variant in ("outfit","equipped"):
        def get(view):
            return next((data[n] for n in (f'{variant}-{view}.png',f'{view}.png') if n in data),{})
        views={v:get(v) for v in ('front','back')}
        sides={v:get(v) for v in ('left','right','side') if get(v).get('status')=='diagnostic'}
        complete='left' in sides and 'right' in sides
        if any(v.get('status')!='diagnostic' for v in views.values()) or not sides:
            result[variant]={'status':'missing-mask','fourDirectionComplete':False};continue
        views.update(sides)
        normalized={}
        for view,record in views.items():
            box=record["boxPx"]
            height=box[3]-box[1]+1
            normalized[view]={round(r["heightFraction"]*100):r["widthPx"]/height for r in record["rows"]}
        rows=[]
        for i in sorted(set.intersection(*(set(v) for v in normalized.values()))):
            f,b=(normalized[v][i] for v in ('front','back'))
            side_values=[normalized[v][i] for v in sides if v!='side' or not complete]
            depth=sum(side_values)/len(side_values)
            rows.append(dict(heightFraction=i/100,widthOverHeight=f,depthOverHeight=depth,backWidthOverHeight=b,frontBackDifference=abs(f-b),sideDisagreement=max(side_values)-min(side_values)))
        result[variant]=dict(status="diagnostic",rows=rows,reviewRequired=True,approved=False,anatomyInferred=False,metricScaleKnown=False,fourDirectionComplete=complete,reviewedViews=list(views))
    return result

if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:])
    result=compare(json.loads(src.read_text()))
    dst.write_text(json.dumps(result,indent=2))
    print({k:(v["status"],len(v.get("rows",[]))) for k,v in result.items()})
