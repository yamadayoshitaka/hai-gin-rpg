import {REGENT_LABELS} from './regent-profile.mjs';
// Original v5 combat key poses; positions in fractions of standing height.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a+(b-a)*t,R=Math.PI/180;
const P=(hip,chest,shift,drop,lean,hand,off,blade=[0,1,.15],grip=.9)=>({hip,chest,shift,drop,lean,hand,off,blade,grip});
const G=P(-9,-7,[0,-.01],.025,7,[-.13,.73,.19],[.13,.76,.15]);
const S=P(-13,-8,[0,-.015],.018,4,[-.14,.66,.20],[.14,.59,.12],[.32,.78,.43],.94);
const C=P(0,0,[0,-.025],.06,12,[-.10,.87,.13],[.10,.87,.13],[0,1,0],.8);
// Preserve the authored impact at .54 and add distinct anticipation,
// acceleration and follow-through poses for non-held attacks.
function attackPhases(label,prep,hit,{sword,hold,kind}){
 const start=sword?S:G,end=sword&&(label==='剣の構え'||label==='勝利の構え')?hit:start;
 const blend=(a,b,t)=>Object.fromEntries(Object.keys(a).map(k=>[k,Array.isArray(a[k])?a[k].map((v,i)=>mix(v,b[k][i],t)):mix(a[k],b[k],t)]));
 if(hold||kind!=='attack')return [{t:0,...start},{t:.23,...prep},{t:.54,...hit},{t:.76,...(hold?hit:start)},{t:1,...end}];
 const wind=blend(start,prep,.38),drive=blend(prep,hit,.32),follow=blend(hit,end,.20);
 // Torso initiates the transition before the distal hand catches up.
 drive.hip=mix(prep.hip,hit.hip,.58);drive.chest=mix(prep.chest,hit.chest,.44);
 drive.shift=prep.shift.map((v,i)=>mix(v,hit.shift[i],.55));
 return [{t:0,...start},{t:.10,...wind},{t:.23,...prep},{t:.39,...drive},{t:.54,...hit},{t:.64,...follow},{t:.76,...end},{t:1,...end}];
}
const A=(label,prep,hit,{duration=1.45,kind='attack',sword=false,chant='',reading='',hold=false}={})=>({label,kind,duration,sword,chant,reading,keys:attackPhases(label,prep,hit,{sword,hold,kind})});
const D=(label,prep,hit,opts={})=>{
 const c=A(label,prep,hit,{...opts,kind:'defense',hold:true,duration:1.7});
 const start=c.keys[0],end=c.keys.at(-1);
 const blend=(a,b,t)=>Object.fromEntries(Object.keys(prep).map(k=>[k,Array.isArray(a[k])?a[k].map((v,i)=>mix(v,b[k][i],t)):mix(a[k],b[k],t)]));
 const brace=blend(start,prep,.65),absorb=blend(prep,hit,.75);
 absorb.drop=Math.max(prep.drop,hit.drop)+.008;
 c.keys=[start,{t:.12,...brace},{t:.23,...prep},{t:.40,...absorb},{t:.54,...hit},{t:.76,...hit},{t:.90,...blend(hit,end,.65)},end];
 return c;
};
// Casting anticipation, sustained gathering, release and controlled recovery.
// Preserve the authored release and hold times.
function castPhases(prep,hit,kind){
 const blend=(a,b,t)=>Object.fromEntries(Object.keys(a).map(k=>[k,Array.isArray(a[k])?a[k].map((v,i)=>mix(v,b[k][i],t)):mix(a[k],b[k],t)]));
 const gather=blend(prep,hit,.08),charge=blend(prep,hit,.16),release=blend(prep,hit,.46);
 gather.drop=prep.drop+.008;charge.drop=prep.drop+.012;
 release.hip=mix(prep.hip,hit.hip,.62);release.chest=mix(prep.chest,hit.chest,.58);
 const settle=blend(hit,G,kind==='defense'?.25:.42);
 return [{t:0,...G},{t:.09,...blend(G,prep,.35)},{t:.18,...prep},{t:.34,...gather},{t:.49,...charge},{t:.61,...release},{t:.72,...hit},{t:.86,...hit},{t:.94,...settle},{t:1,...G}];
}
const M=(label,prep,hit,chant,reading,kind='attack')=>{
 const keys=castPhases(prep,hit,kind);
 const ritual=/召喚|精霊/.test(label),heal=/回復|治癒|祈り|加護/.test(label),lightning=/雷/.test(label);
 for(const k of keys){
  if(k.t<=.18||k.t>=.72)continue;
  const phase=(k.t-.18)/.54,w=Math.sin(Math.PI*phase);
  const spread=ritual?.065:heal?.035:lightning?.018:.025;
  k.hand=[k.hand[0]-spread*w,k.hand[1]+(ritual?.045:.018)*w,k.hand[2]];
  k.off=[k.off[0]+spread*w,k.off[1]+(heal?.04:.015)*w,k.off[2]];
  k.chest+=(lightning?8:ritual?4:2)*w;
 }
 return {label,kind,duration:2.8,chant,reading,keys};
};
const gather=P(0,0,[0,-.01],.025,4,[-.095,.76,.20],[.095,.76,.20],[0,1,0],.14);
const raise=P(0,0,[0,0],.015,-4,[-.16,.94,.12],[.16,.94,.12],[0,1,0],.13);
const guard=P(-15,-8,[0,-.025],.045,9,[-.09,.80,.19],[.09,.81,.16],[0,1,.1],.95);
// Add authored transition poses without shifting original contact keys.
function comboPhases(keys,phases){
 const extra=phases.map(([t,i,j,w])=>{
 const a=keys[i],b=keys[j],p={t};
 for(const k of ['hip','chest','drop','lean','grip'])p[k]=mix(a[k],b[k],k==='hip'?Math.min(1,w+.15):k==='chest'?Math.min(1,w+.08):w);
 for(const k of ['shift','hand','off','blade'])p[k]=a[k].map((v,n)=>mix(v,b[k][n],w));
 return p;
 });
 return [...keys,...extra.filter(q=>!keys.some(k=>Math.abs(k.t-q.t)<1e-8))].sort((a,b)=>a.t-b.t);
}
export const COMBAT=Object.freeze({
 low_cut_true:A('下段・膝斬り',P(-26,-17,[-.025,-.03],.14,26,[-.18,.38,.09],[.12,.46,.14],[-.80,-.45,.22]),P(25,17,[.02,.06],.15,31,[-.02,.28,.39],[.12,.38,.18],[.48,-.59,.72]),{sword:true,duration:1.05}),
 low_sweep:A('下段・強足払い',P(-39,-25,[-.04,-.05],.16,32,[-.22,.35,.02],[.12,.44,.10],[-.90,-.39,.15]),P(38,25,[.045,.09],.19,35,[.12,.25,.36],[.12,.36,.14],[.82,-.48,.35]),{sword:true,duration:1.65}),
 high_quick:A('上段・頭上斬り',P(-21,-16,[0,-.02],.02,0,[-.13,.95,.06],[.12,.76,.15],[-.22,.92,-.3]),P(24,16,[.02,.06],.03,9,[-.05,.83,.36],[.12,.73,.15],[.65,.18,.74]),{sword:true,duration:1.12}),
 high_heavy:A('上段・強兜割り',P(-29,-20,[-.02,-.045],.045,-4,[-.13,1.03,-.02],[.10,.85,.11],[0,.8,-.6]),P(30,20,[.025,.10],.08,19,[-.06,.72,.40],[.12,.69,.13],[.04,-.34,.94]),{sword:true,duration:1.78}),
 arena_evade:{label:'剣士の後方・奥行きステップ回避',kind:'defense',duration:.46,sword:true,keys:[{t:0,...S},{t:.18,...P(-8,-5,[0,0],.075,10,[-.10,.72,.19],[.10,.67,.14],[.25,.87,.42])},{t:.48,...P(-12,-7,[0,0],.05,3,[-.10,.74,.18],[.10,.68,.14],[.25,.87,.42])},{t:.78,...P(-10,-6,[0,0],.075,6,[-.10,.72,.19],[.10,.67,.14],[.25,.87,.42])},{t:1,...S}]},
 dash_slash:A('ダッシュ斬り',P(-28,-20,[0,-.03],.05,14,[-.19,.82,.10],[.12,.67,.13],[-.45,.85,.1]),P(28,19,[.02,.09],.045,18,[-.06,.69,.39],[.12,.65,.14],[.65,-.3,.7]),{sword:true,duration:1.55}),
 circle_slash:A('回り込み斬り',P(-35,-18,[-.06,-.01],.055,10,[-.23,.77,.08],[.13,.65,.12],[-.8,.45,.2]),P(34,22,[.10,.06],.04,12,[.12,.69,.34],[.12,.65,.15],[.75,-.2,.65]),{sword:true,duration:1.75}),
 guard_counter:A('防御から反撃',P(-12,-8,[0,-.04],.05,7,[-.08,.90,.19],[.12,.72,.12],[.83,.4,.1]),P(23,18,[0,.06],.035,12,[-.06,.74,.36],[.13,.64,.13],[.15,.05,1]),{sword:true,duration:1.85}),
 triple_slash:{label:'三連斬り',kind:'attack',duration:2.65,sword:true,keys:comboPhases([{t:0,...S},{t:.12,...P(-25,-19,[0,-.03],.04,6,[-.20,.89,.08],[.13,.63,.12],[-.6,.8,.1])},{t:.29,...P(27,19,[.02,.05],.04,10,[.15,.62,.34],[.12,.65,.12],[.8,-.35,.5])},{t:.48,...P(-24,-18,[0,.03],.04,9,[-.18,.73,.32],[.12,.65,.13],[-.8,.15,.55])},{t:.62,...P(-18,-10,[0,.01],.04,6,[-.14,.91,.07],[.12,.70,.13],[.1,.95,-.2])},{t:.78,...P(28,18,[.01,.08],.05,14,[-.04,.64,.39],[.12,.65,.13],[.1,-.65,.75])},{t:1,...S}],[[0.2,1,2,0.35],[0.37,2,3,0.3],[0.55,3,4,0.45],[0.7,4,5,0.35],[0.87,5,6,0.25]])},
 double_slash:{label:'二連斬り',kind:'attack',duration:2.15,sword:true,keys:comboPhases([{t:0,...S},{t:.15,...P(-31,-18,[-.03,-.02],.025,4,[-.23,.91,.05],[.15,.63,.12],[-.52,.85,-.25])},{t:.34,...P(28,18,[.025,.06],.035,10,[.15,.57,.31],[.15,.61,.12],[.78,-.45,.35])},{t:.49,...P(24,14,[.025,.02],.04,6,[.21,.63,.11],[.12,.64,.18],[.9,.10,-.15])},{t:.70,...P(-30,-21,[-.025,.07],.035,12,[-.20,.72,.32],[.12,.65,.14],[-.85,.1,.45])},{t:1,...S}],[[0.23,1,2,0.34],[0.4,2,3,0.25],[0.6,3,4,0.38],[0.81,4,5,0.22]])},
 rising_cut:A('斬り上げ',P(-29,-20,[-.035,-.04],.055,14,[-.25,.46,.04],[.14,.64,.13],[-.7,-.65,.1]),P(23,18,[.03,.06],.012,2,[.04,.92,.31],[.15,.65,.13],[.28,.88,.3]),{sword:true,duration:1.52}),
 step_slash:A('踏み込み斬り',P(-25,-18,[-.02,-.055],.035,7,[-.18,.88,.02],[.12,.65,.16],[-.22,.91,-.25]),P(25,17,[.025,.10],.055,17,[-.06,.59,.39],[.15,.65,.12],[.17,-.65,.72]),{sword:true,duration:1.62}),
 low_cut:A('下段斬り',P(-30,-21,[-.025,-.025],.105,16,[-.19,.48,.07],[.13,.52,.12],[-.85,-.32,.16]),P(29,22,[.035,.085],.125,22,[.04,.36,.39],[.12,.46,.18],[.60,-.47,.64]),{sword:true,duration:1.68}),
 riposte:{label:'受け流しから反撃',kind:'attack',duration:2.1,sword:true,keys:comboPhases([{t:0,...S},{t:.18,...P(-12,-8,[0,-.025],.035,5,[-.06,.80,.24],[.12,.64,.16],[.68,.68,.2])},{t:.34,...P(17,12,[.02,-.015],.032,7,[.13,.75,.25],[.11,.63,.15],[.83,.45,.1])},{t:.51,...P(-18,-12,[-.015,-.02],.035,8,[-.17,.66,.06],[.13,.64,.14],[.1,.14,1])},{t:.69,...P(24,15,[.02,.075],.03,11,[-.07,.72,.41],[.13,.63,.14],[.04,.02,1])},{t:1,...S}],[[0.26,1,2,0.45],[0.43,2,3,0.35],[0.6,3,4,0.35],[0.8,4,5,0.25]])},
 low_guard:{label:'下段・脚の剣防御',kind:'defense',sword:true,duration:.38,keys:[{t:0,...S},{t:.48,...P(-12,-8,[0,-.025],.14,25,[-.10,.36,.28],[.11,.42,.14],[.92,-.16,.25])},{t:1,...P(-12,-8,[0,-.025],.14,25,[-.10,.36,.28],[.11,.42,.14],[.92,-.16,.25])}]},
 high_guard:{label:'上段・頭上の剣防御',kind:'defense',sword:true,duration:.38,keys:[{t:0,...S},{t:.48,...P(-9,-6,[0,-.025],.04,4,[-.12,.91,.21],[.12,.81,.16],[.97,.07,.18])},{t:1,...P(-9,-6,[0,-.025],.04,4,[-.12,.91,.21],[.12,.81,.16],[.97,.07,.18])}]},
 retreat_guard:D('後退しながら防御',S,P(-18,-12,[0,-.08],.035,8,[-.10,.76,.22],[.14,.63,.13],[.53,.74,.38]),{sword:true}),
 sword_salute:A('剣士の敬礼',S,P(0,0,[0,0],.005,1,[-.045,.79,.19],[.16,.56,.08],[0,1,.05]),{sword:true,duration:2.5,hold:true}),

 pursuit_stab:{label:'跳躍追い打ち',kind:'attack',duration:1.38,sword:true,keys:[{t:0,...S},{t:.16,...P(0,0,[0,0],.12,24,[-.13,.63,.18],[.12,.65,.18],[0,.9,.2])},{t:.35,...P(0,0,[0,.04],.03,5,[-.08,.94,.18],[.08,.92,.18],[0,.75,.65])},{t:.49,...P(0,0,[0,.08],.05,18,[-.04,.78,.30],[.04,.76,.30],[0,-.94,.34])},{t:.66,...P(0,0,[0,.12],.23,38,[-.04,.37,.36],[.04,.39,.36],[0,-.98,.20])},{t:.80,...P(0,0,[0,.12],.18,28,[-.04,.46,.34],[.04,.47,.34],[0,-.98,.20])},{t:1,...S}]},
 jump_slash:{label:'ジャンプ斬り',kind:'attack',duration:1.85,sword:true,keys:[{t:0,...S},{t:.18,...P(-16,-12,[0,-.025],.10,20,[-.12,.64,.12],[.1,.66,.12],[.1,.9,.3])},{t:.37,...P(-22,-17,[0,.025],.025,-5,[-.12,.96,.12],[.12,.8,.12],[.1,.95,-.28])},{t:.55,...P(20,14,[0,.12],.02,15,[-.04,.65,.34],[.12,.72,.15],[.05,-.85,.52])},{t:.70,...P(12,8,[0,.16],.10,18,[-.08,.58,.25],[.1,.64,.12],[.12,-.6,.6])},{t:1,...P(-13,-8,[0,.14],.018,4,[-.14,.66,.20],[.14,.59,.12],[.32,.78,.43],.94)}]},
 ready_sword:D('剣の構え',G,P(-16,-10,[0,-.02],.035,6,[-.13,.76,.23],[.12,.75,.15],[.20,.85,.45]),{sword:true}),
 hit_react:{label:'被弾・立て直し',kind:'defense',sword:true,duration:1.7,keys:[{t:0,...S},{t:.075,...P(-19,-25,[0,-.045],.025,-12,[-.19,.70,.12],[.19,.82,.10],[.25,.6,.4])},{t:.20,...P(-29,-19,[-.018,-.085],.085,12,[-.21,.58,.12],[.19,.72,.18],[.32,.66,.4])},{t:.39,...P(-18,-11,[-.01,-.045],.10,19,[-.16,.59,.18],[.16,.67,.18],[.32,.78,.43])},{t:.68,...P(-12,-8,[0,-.018],.04,8,[-.14,.66,.20],[.14,.65,.15],[.32,.78,.43])},{t:1,...S}]},
 victory:A('勝利の構え',G,P(0,0,[0,0],.005,-3,[-.13,.98,.08],[.15,.67,.12],[.12,.95,.05]),{sword:true,duration:2.2,hold:true}),
 straight:A('腰を入れたストレート',P(-32,-20,[-.04,-.04],.045,7,[-.16,.68,.02],[.09,.81,.16]),P(30,16,[.035,.07],.022,12,[-.07,.78,.43],[.10,.79,.14]),{duration:1.23}),
 hook:A('フック',P(-38,-24,[-.045,-.035],.045,8,[-.28,.72,.05],[.10,.78,.13]),P(36,22,[.045,.045],.035,12,[.15,.77,.25],[.09,.81,.12])),
 uppercut:A('アッパーカット',P(-25,-20,[-.04,-.04],.075,18,[-.15,.53,.08],[.09,.79,.14]),P(24,13,[.025,.05],.009,0,[-.055,.92,.24],[.10,.77,.13])),
 palm:A('掌底',P(-24,-15,[-.025,-.03],.04,8,[-.16,.69,.05],[.10,.79,.14]),P(23,12,[.025,.065],.02,10,[-.06,.78,.40],[.10,.78,.13],[0,1,0],.08)),
 slash_down:A('縦斬り',P(-23,-18,[-.025,-.03],.025,-3,[-.13,.99,.01],[.12,.70,.15],[.05,.9,-.5]),P(22,13,[.025,.055],.045,16,[-.08,.55,.34],[.13,.72,.14],[.10,-.85,.55]),{sword:true,duration:1.65}),
 slash_diag:A('袈裟斬り',P(-33,-23,[-.035,-.035],.035,4,[-.24,.88,.04],[.12,.72,.15],[-.55,.8,-.25]),P(28,19,[.035,.045],.035,12,[.13,.56,.29],[.12,.76,.13],[.75,-.55,.32]),{sword:true}),
 slash_horizontal:A('横薙ぎ',P(-37,-23,[-.045,-.025],.04,6,[-.31,.69,.04],[.12,.76,.15],[-1,.12,-.18]),P(35,20,[.04,.055],.035,10,[.23,.70,.25],[.13,.76,.12],[.95,.10,.25]),{sword:true}),
 thrust:A('突き',P(-22,-14,[-.035,-.04],.04,6,[-.17,.63,.06],[.13,.77,.13],[0,.05,1]),P(22,14,[.025,.075],.03,12,[-.09,.71,.44],[.12,.77,.12],[0,.05,1]),{sword:true,duration:1.3}),
 reverse_cut:A('逆袈裟',P(22,18,[.025,-.025],.035,9,[.12,.54,.15],[.13,.76,.13],[.8,-.4,.2]),P(-25,-19,[-.035,.05],.025,2,[-.23,.88,.24],[.12,.73,.13],[-.65,.75,.25]),{sword:true}),
 quick_slash:A('素早い横斬り',P(-30,-18,[-.03,-.02],.04,12,[-.25,.68,.05],[.10,.77,.15],[-1,0,.2]),P(28,18,[.03,.04],.04,13,[.16,.69,.30],[.12,.76,.13],[1,0,.25]),{sword:true,duration:1.05}),
 dagger:A('短剣突き',P(-25,-18,[-.03,-.025],.04,8,[-.22,.71,.03],[.08,.79,.18],[-.5,.7,.2]),P(25,17,[.035,.06],.035,12,[-.05,.73,.37],[.11,.78,.13],[.3,.1,1]),{sword:true,duration:1.1}),
 throw_star:A('手裏剣投げ',P(-25,-18,[-.03,-.035],.035,6,[-.22,.86,.02],[.11,.69,.13]),P(24,18,[.025,.06],.025,12,[-.07,.78,.40],[.13,.72,.12],[0,1,0],.1),{duration:1.15}),
 shield_bash:A('盾打ち',P(-24,-18,[-.035,-.04],.05,10,[-.13,.75,.13],[.12,.69,.07]),P(20,13,[.025,.07],.045,15,[-.13,.72,.14],[.06,.74,.36])),
 bow_shot:A('弓を引いて射る',P(-22,-20,[-.015,-.02],.018,3,[-.07,.85,.16],[.22,.78,.30]),P(-30,-24,[-.015,0],.02,4,[-.15,.85,.015],[.23,.79,.36],[0,1,0],.15),{duration:2.05}),
 bow_high:A('上方射撃',P(-18,-16,[-.015,-.02],.02,1,[-.08,.86,.12],[.21,.91,.28]),P(-26,-20,[0,0],.02,-4,[-.15,.90,.01],[.22,.98,.30],[0,1,0],.12),{duration:2.15}),
 bow_quick:A('速射',P(-15,-16,[0,-.02],.025,4,[-.09,.80,.12],[.18,.76,.28]),P(-23,-20,[0,.015],.02,5,[-.15,.83,.02],[.19,.77,.35],[0,1,0],.12),{duration:1.2}),
 fire:M('炎の詠唱・放出',gather,P(14,12,[.02,.035],.025,9,[-.13,.77,.37],[.13,.77,.30],[0,1,0],.05),'炎よ、我が前に集え。','ほのおよ、わがまえにあつまえ。'),
 ice:M('氷の詠唱・放出',P(0,0,[0,-.02],.03,2,[-.07,.82,.17],[.07,.82,.17],[0,1,0],.08),P(0,0,[0,.035],.045,8,[-.22,.74,.35],[.22,.74,.35],[0,1,0],.05),'氷よ、静かに広がれ。','こおりよ、しずかにひろがれ。'),
 lightning:M('雷の詠唱・放出',raise,P(15,16,[.02,.025],.045,13,[-.12,.68,.38],[.15,.84,.22],[0,1,0],.1),'雷よ、天空より降れ。','いかずちよ、てんくうよりふれ。'),
 heal:M('回復の祈り',P(0,0,[0,0],.018,4,[-.055,.75,.14],[.055,.75,.14],[0,1,0],.08),P(0,0,[0,.015],.018,3,[-.18,.83,.22],[.18,.83,.22],[0,1,0],.08),'光よ、傷を癒やせ。','ひかりよ、きずをいやせ。'),
 holy:M('聖光の詠唱',raise,P(12,8,[0,.03],.03,6,[-.13,.86,.34],[.13,.78,.25],[0,1,0],.1),'聖なる光よ、道を照らせ。','せいなるひかりよ、みちをてらせ。'),
 summon:M('召喚の契約',gather,P(0,0,[0,0],.025,-3,[-.27,.91,.18],[.27,.91,.18],[0,1,0],.06),'契約の精霊よ、姿を現せ。','けいやくのせいれいよ、すがたをあらわせ。'),
 summon_order:M('召喚獣への号令',raise,P(15,10,[.02,.035],.02,8,[-.06,.78,.42],[.17,.70,.13],[0,1,0],.12),'精霊よ、我らを導け。','せいれいよ、われらをみちびけ。'),
 sword_guard:{label:'中段・胴の剣防御',kind:'defense',sword:true,duration:.36,keys:[{t:0,...S},{t:.48,...P(-8,-6,[0,-.03],.055,8,[-.11,.62,.25],[.10,.61,.15],[.87,.32,.22])},{t:1,...P(-8,-6,[0,-.03],.055,8,[-.11,.62,.25],[.10,.61,.15],[.87,.32,.22])}]},
 parry:D('剣で受け流す',P(-18,-12,[-.02,-.02],.04,7,[-.18,.74,.16],[.12,.78,.13],[-.65,.7,.1]),P(18,12,[.025,-.015],.04,7,[.12,.84,.23],[.13,.75,.13],[.75,.6,.1]),{sword:true}),
 shield_guard:D('盾構え',guard,P(-12,-7,[0,-.04],.055,10,[-.13,.72,.12],[.04,.78,.27])),
 shield_high:D('上段防御',guard,P(0,0,[0,-.045],.055,8,[-.13,.79,.13],[.05,.91,.23])),
 fist_guard:D('拳のガード',guard,C),
 forearm_block:D('前腕受け',guard,P(14,12,[.02,-.02],.045,8,[.04,.87,.17],[.10,.73,.14])),
 dodge:D('身をかわす',G,P(20,15,[.075,-.045],.07,18,[-.11,.78,.12],[.13,.81,.12])),
 backstep:D('後方回避',G,P(-10,-8,[0,-.085],.045,3,[-.13,.76,.15],[.13,.78,.13])),
 bow_evade:D('弓を引いて回避',G,P(-20,-12,[.05,-.055],.065,13,[-.15,.76,.09],[.21,.72,.18])),
 barrier:M('魔法障壁',gather,P(0,0,[0,-.025],.045,7,[-.16,.80,.31],[.16,.80,.31],[0,1,0],.06),'守りの結界よ、ここに。','まもりのけっかいよ、ここに。','defense'),
 ward:M('加護の祈り',gather,raise,'光の加護よ、我らを包め。','ひかりのかごよ、われらをつつめ。','defense'),
 summon_guard:M('守護精霊の召喚',raise,P(0,0,[0,-.025],.04,5,[-.22,.75,.25],[.22,.75,.25],[0,1,0],.1),'守護の精霊よ、我らを守れ。','しゅごのせいれいよ、われらをまもれ。','defense')
});
export const REGENT_COMBAT=Object.freeze(Object.fromEntries(Object.entries(REGENT_LABELS).filter(([id])=>COMBAT[id]).map(([id,label])=>{const source=COMBAT[id],defense=source.kind==='defense',low=/low/.test(id),high=/high|jump/.test(id),thrust=/thrust|step|pursuit|riposte/.test(id),ready=P(-5,-4,[0,-.012],.014,2,[-.16,.68,.18],[.14,.76,.16],[.03,.99,.08],.94);const keys=source.keys.map((k,j)=>{if(j===0||j===source.keys.length-1&&!defense)return {t:k.t,...ready};const height=low?.42:high?.91:.70;return {t:k.t,...P(k.hip*.50,k.chest*.48,[k.shift[0]*.55,k.shift[1]*.72],k.drop*.66,k.lean*.55,[defense?-.10:thrust?-.12:k.hand[0]*.85,defense?.72:height+(j%2?.07:-.025),defense?.24:thrust?.38:k.hand[2]*.86],[.14,.73+(j%2?.085:0),.21+(defense?.09:.05)],[defense?.72:thrust?.04:k.blade[0]*.75,defense?.66:thrust?.20:k.blade[1]*.90,defense?.18:thrust?.98:Math.max(.12,k.blade[2])],.93)}});return [id,{...source,label,keys,duration:source.duration,reading:'',chant:''}]})));
export const JOB_COMBAT=Object.freeze({regent:Object.keys(REGENT_COMBAT).filter(k=>k!=='pursuit_stab'),swordsman:['ready_sword','slash_down','slash_diag','slash_horizontal','thrust','double_slash','rising_cut','step_slash','low_cut','low_cut_true','low_sweep','high_quick','high_heavy','jump_slash','dash_slash','circle_slash','triple_slash','guard_counter','riposte','sword_guard','parry','high_guard','low_guard','retreat_guard','arena_evade','hit_react','victory','sword_salute'],knight:['slash_down','reverse_cut','thrust','sword_guard','parry'],shield:['shield_bash','slash_down','thrust','shield_guard','shield_high'],monk:['straight','hook','uppercut','palm','fist_guard','forearm_block','dodge'],thief:['dagger','quick_slash','thrust','dodge','backstep'],ninja:['quick_slash','reverse_cut','throw_star','dodge','forearm_block'],archer:['bow_shot','bow_high','bow_quick','bow_evade','backstep'],mage:['fire','ice','lightning','barrier','backstep'],priest:['heal','holy','palm','ward','barrier'],summoner:['summon','summon_order','holy','summon_guard','barrier']});
// Shape-preserving time-aware Hermite interpolation: continuous velocity at
// intermediate poses, zero velocity at endpoints and intentional holds.
// Keeps authored extrema and timing; avoids stop/start at every combat key.
const channelCache=new WeakMap();
function compiledChannels(keys){
 let cached=channelCache.get(keys);if(cached)return cached;
 cached={};
 for(const [name,count] of [['hip',1],['chest',1],['drop',1],['lean',1],['grip',1],['shift',2],['hand',3],['off',3],['blade',3]]){
  cached[name]=Array.from({length:count},(_,n)=>{
   const values=keys.map(q=>Array.isArray(q[name])?q[name][n]:q[name]);
   const slopes=values.map((v,j)=>{
    if(j===0||j===values.length-1)return 0;
    const hl=keys[j].t-keys[j-1].t,hr=keys[j+1].t-keys[j].t;
    const dl=(v-values[j-1])/hl,dr=(values[j+1]-v)/hr;
    if(hl<=0||hr<=0||!Number.isFinite(dl)||!Number.isFinite(dr)||dl*dr<=0)return 0;
    const w1=2*hr+hl,w2=hr+2*hl;
    return (w1+w2)/(w1/dl+w2/dr);
   });
   return values.slice(0,-1).map((x,i)=>{const y=values[i+1],h=keys[i+1].t-keys[i].t;const m0=h*slopes[i],m1=h*slopes[i+1];return [x,y,m0,2*x-2*y+m0+m1,-3*x+3*y-2*m0-m1]});
  });
 }
 channelCache.set(keys,cached);return cached;
}
function motionChannel(channel,i,f){
 const [x,y,m0,c3,c2]=channel[i];if(x===y)return x;
 return clamp(((c3*f+c2)*f+m0)*f+x,Math.min(x,y),Math.max(x,y));
}
// Interpolate weapon orientation on the unit sphere rather than shrinking
// the blade direction during wide swings. Preserve authored endpoints.
const bladeCache=new WeakMap();
function bladeDirection(a,b,t){
 let pairs=bladeCache.get(a);if(!pairs){pairs=new WeakMap();bladeCache.set(a,pairs);}
 let arc=pairs.get(b);
 const norm=v=>{const n=Math.hypot(...v);return n>1e-8?v.map(x=>x/n):[0,1,0]};
 if(!arc){
  const x=norm(a),y=norm(b),dot=clamp(x.reduce((s,v,i)=>s+v*y[i],0),-1,1);
  let axis=y.map((v,i)=>v-dot*x[i]);
  if(Math.hypot(...axis)<1e-7){const basis=Math.abs(x[0])<.8?[1,0,0]:[0,1,0];const proj=x.reduce((s,v,i)=>s+v*basis[i],0);axis=basis.map((v,i)=>v-proj*x[i]);}
  arc={x,y,axis:norm(axis),angle:Math.acos(dot),linear:dot>.9995};pairs.set(b,arc);
 }
 const {x,y,axis,angle,linear}=arc;
 if(linear)return norm(x.map((v,i)=>mix(v,y[i],t)));
 const co=Math.cos(angle*t),si=Math.sin(angle*t);
 return norm(x.map((v,i)=>v*co+axis[i]*si));
}
export function sampleCombat(id,time,{ageTempo=1,amp=1,hand='r',build='normal',job='swordsman',weaponLength=.48,gripSpacing=.10,twoHanded=false}={}){const c=(job==='regent'?REGENT_COMBAT[id]:null)||COMBAT[id];if(!c)return null;const u=clamp(time*ageTempo*(build==='fat'?.88:1)/c.duration,0,1);let lo=1,hi=c.keys.length-1;while(lo<hi){const mid=(lo+hi)>>>1;if(u<=c.keys[mid].t)hi=mid;else lo=mid+1;}const segment=lo-1,a=c.keys[segment],b=c.keys[lo];const f=b.t>a.t?clamp((u-a.t)/(b.t-a.t),0,1):0,s=f*f*(3-2*f),p={u,kind:c.kind,sword:!!c.sword,chant:c.chant||''};const channels=compiledChannels(c.keys);for(const k of ['hip','chest','drop','lean','grip'])p[k]=motionChannel(channels[k][0],segment,f);for(const k of ['shift','hand','off','blade']){if(k==='blade'&&c.sword)continue;p[k]=channels[k].map(ch=>motionChannel(ch,segment,f));}if(c.sword){
 const moving=c.kind==='attack'&&segment>0&&segment<c.keys.length-2;
 // Keep a minimum angular progression during active swings; held poses
 // and entry/exit retain eased timing.
 p.blade=bladeDirection(a.blade,b.blade,moving?mix(s,f,.35):s);
 p.grip=clamp(p.grip,.85,1);
 // Export grip-space targets without changing the authored wrist path.
 p.weaponGrip=p.hand.slice();
 const length=Number.isFinite(weaponLength)?Math.max(0,weaponLength):.48;
 p.weaponTip=p.hand.map((v,i)=>v+p.blade[i]*length);
 if(twoHanded){
  const spacing=Number.isFinite(gripSpacing)?clamp(gripSpacing,0,.35):.10;
  p.secondaryGrip=p.hand.map((v,i)=>v-p.blade[i]*spacing);
  // Explicit two-handed clips use the same grip target for the off-hand.
  p.off=p.secondaryGrip.slice();
 }
 }const mirror=hand==='l'?-1:1;p.hip*=mirror*amp*R;p.chest*=mirror*amp*R;p.lean*=R;p.shift[0]*=mirror*amp;p.shift[1]*=amp;p.hand[0]*=mirror;p.off[0]*=mirror;p.blade[0]*=mirror;if(p.weaponGrip){p.weaponGrip[0]*=mirror;p.weaponTip[0]*=mirror;if(p.secondaryGrip)p.secondaryGrip[0]*=mirror;}p.drop*=amp;p.handSide=hand;p.offSide=hand==='l'?'r':'l';return p}
