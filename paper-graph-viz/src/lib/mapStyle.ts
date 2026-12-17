import type { PaperNode } from '../types';

type Point = [number, number];
// Initial positions only. After startup the links and repulsion determine the layout.
const wide: Record<string, Point> = {
  'hub-medical':[.42,.51], 'cat-3d':[.31,.27], 'cat-diag':[.29,.72],
  'cat-trust':[.59,.26], 'cat-general':[.74,.59],
  'proj-deeppet':[.20,.10], 'p-ultrags':[.123,.32], 'p-ahu':[.092,.55],
  'p-purevision':[.25,.91], 'p-emnet':[.12,.81], 'p-easylens':[.405,.865], 'p-m3detect':[.75,.15],
  'p-vdect':[.58,.107], 'p-dard':[.885,.50], 'p-conductor':[.806,.875],
};
const tall: Record<string, Point> = {
  'hub-medical':[.48,.49], 'cat-3d':[.25,.26], 'cat-diag':[.23,.69],
  'cat-trust':[.68,.26], 'cat-general':[.74,.69],
  'proj-deeppet':[.36,.055], 'p-ultrags':[.12,.085], 'p-ahu':[.167,.455],
  'p-purevision':[.43,.69], 'p-emnet':[.14,.875], 'p-easylens':[.373,.90], 'p-m3detect':[.635,.06],
  'p-vdect':[.844,.445], 'p-dard':[.866,.87], 'p-conductor':[.627,.895],
};
export function seedPosition(node:PaperNode, width:number, height:number):Point {
  const layout = width<600 ? tall : wide;
  const [x,y] = layout[node.id] ?? layout[node.pillarId ?? ''] ?? [.5,.5];
  return [(x-.5)*width,(y-.5)*height];
}

const styles:Record<string,[string,string,string]> = {
  'hub-medical':['#3268ca','#ffffff','M1 12h6l3-8 4 16 3-8h6'],
  'cat-3d':['#39a6bf','#155a73','M12 2 2 7l10 5 10-5z M2 12l10 5 10-5 M2 17l10 5 10-5'],
  'cat-diag':['#53aa79','#226044','M16 16l6 6 M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0 M6 10h2l2-4 2 8 1-4h2'],
  'cat-trust':['#9671cd','#55388a','M12 2 3 6v5q0 7 9 11 9-4 9-11V6z M8 12l3 3 5-6'],
  'cat-general':['#5365ba','#ffffff','M12 3a9 9 0 1 0 .01 0 M3 12h18 M12 3q-8 9 0 18 8-9 0-18'],
};
const icons = Object.fromEntries(Object.entries(styles).map(([id,s])=>[id,new Path2D(s[2])]));
export function radius(n:PaperNode,unit:number) {
  if (n.role === 'paper') return (9 + Math.min(3, Math.sqrt(n.citations))) * unit;
  // Keep room for direction names on narrow screens.
  const main = n.role === 'hub';
  return Math.min((main ? 60 : 50) * unit, main ? 56 : 43);
}
export function drawNode(n:PaperNode,ctx:CanvasRenderingContext2D,unit:number,active:boolean,dim:boolean,hit?:string) {
  const main=n.role==='hub', paper=n.role==='paper';
  const [accent,ink]=styles[n.pillarId ?? n.id] ?? styles['hub-medical'];
  const r=radius(n,unit), label=n.shortLabel ?? n.title;
  ctx.save();
  ctx.translate(n.x??0,n.y??0);
  const circle=(size:number,fill:string)=>{
    ctx.beginPath(); ctx.arc(0,0,size,0,Math.PI*2);
    ctx.fillStyle=fill; ctx.fill();
  };
  const font=Math.max(10,unit*13);
  const offset=r+font*.95;
  ctx.font='600 '+font+'px system-ui,sans-serif';
  if(hit){
    circle(Math.max(14,r+3),hit);
    if(paper){
      const w=ctx.measureText(label).width;
      ctx.fillRect(-w/2,offset-font*.6,w,font*1.2);
    }
    ctx.restore(); return;
  }
  ctx.globalAlpha=dim ? .40 : 1;
  circle(r+(active?8:4)*unit,accent+(active?'35':'12'));
  circle(r,'white');
  ctx.lineWidth=active?2.4:1.35;
  ctx.strokeStyle=accent;
  ctx.stroke();
  ctx.textAlign='center'; ctx.textBaseline='middle';
  if(paper){
    circle(r*.67,accent);
    ctx.lineWidth=4;ctx.strokeStyle='white';ctx.lineJoin='round';
    ctx.strokeText(label,0,offset);
    ctx.fillStyle=active?accent:'#25334b';
    ctx.fillText(label,0,offset);
  }else{
    const g=ctx.createLinearGradient(0,-r,0,r);
    g.addColorStop(0,main?(n.id==='cat-general'?'#7986d6':'#508afa'):accent+'0a');
    g.addColorStop(1,main?(n.id==='cat-general'?'#414fa3':'#2154b5'):accent+'2b');
    ctx.fillStyle=g;ctx.fill();
    const iconSize=r*.47;
    ctx.save();ctx.translate(-iconSize/2,-r*.67);ctx.scale(iconSize/24,iconSize/24);
    ctx.strokeStyle=main?'white':ink;ctx.lineWidth=1.9;ctx.lineCap='round';ctx.lineJoin='round';
    ctx.stroke(icons[n.id]);ctx.restore();
    const lines=label.split(' ');
    ctx.fillStyle=ink;
    ctx.font='650 '+r*.255+'px system-ui,sans-serif';
    lines.forEach((line,i)=>ctx.fillText(line,0,r*(.06+i*.31),r*1.72));
  }
  ctx.restore();
}
