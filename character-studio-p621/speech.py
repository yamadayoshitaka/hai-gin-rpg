"""Optional CPU Japanese TTS. Never infer phonemes or substitute unlicensed voices."""
from pathlib import Path
import json,sys,subprocess,shutil,glob
p,q=map(Path,sys.argv[1:]);r=json.loads((p/'request.json').read_text());text=r['dialogue'].strip();prompt=r['prompt'];result={'dialogue':text,'prompt':prompt,'audio':'not-requested','performance':'prompt stored verbatim; not inferred by LLM','lip_sync':'not-generated'}
if text:
    voice=next(iter(glob.glob('/usr/share/hts-voice/**/*.htsvoice',recursive=True)),None)
    dic='/var/lib/mecab/dic/open-jtalk/naist-jdic'
    if shutil.which('open_jtalk') and voice and Path(dic).exists():
        try:
            subprocess.run(['open_jtalk','-x',dic,'-m',voice,'-ow',str(q/'dialogue.wav')],input=text.encode(),check=True,timeout=90);result['audio']='generated';result['voice']=Path(voice).name
        except Exception as e:result['audio']='failed';result['reason']=str(e);(q/'dialogue.wav').unlink(missing_ok=True)
    else:result['audio']='unavailable; install and review licensed Open JTalk voice'
(q/'performance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
