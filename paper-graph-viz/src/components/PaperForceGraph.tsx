import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import type { ForceGraphMethods, LinkObject, NodeObject } from 'react-force-graph-2d';
import type { PaperLink, PaperNode } from '../types';
import { computeHighlight, linkKey } from '../lib/graphUtils';
import { drawNode, radius, seedPosition } from '../lib/mapStyle';
import { forceX, forceY, forceCollide } from 'd3-force';

type Props = {
  graphData: { nodes: PaperNode[]; links: PaperLink[] };
  focusId: string | null;
  onFocus: (id: string | null) => void;
  onSelectNode: (node: PaperNode | null, pos?: { x: number; y: number }) => void;
  onOpenNode: (node: PaperNode) => void;
  resetTick: number;
  zoomRequest: { direction: 'in' | 'out'; sequence: number };
  width: number;
  height: number;
};

export function PaperForceGraph({
  graphData,
  focusId,
  onFocus,
  onSelectNode,
  onOpenNode,
  resetTick,
  zoomRequest,
  width,
  height,
}: Props) {
  const fgRef = useRef<
    ForceGraphMethods<NodeObject<PaperNode>, LinkObject<NodeObject<PaperNode>, PaperLink>> | undefined
  >(undefined);
  const clickTimerRef = useRef<number | null>(null);
  const lastClickRef = useRef<{ id: string; t: number }>({ id: '', t: 0 });
  const [hover,setHover] = useState<string|null>(null);
  const active = hover ?? focusId;
  const unit = width<600 ? Math.min(.78,width/473,height/530) : Math.min(1,width/835,height/360);
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const interactionRef = useRef<HTMLDivElement>(null);

  const hi = useMemo(
    () => computeHighlight(active, graphData.links),
    [active, graphData.links],
  );

  const focusNode = useCallback(
    (node: PaperNode) => {
      const fg = fgRef.current;
      if (!fg || node.x === undefined || node.y === undefined) return;
      const duration = reduced ? 0 : 400;
      fg.centerAt(node.x + (width>680 && node.role === 'paper' ? 110 : 0), node.y, duration);
      fg.zoom(node.role === 'paper' ? 1.45 : 1.18, duration);
    },
    [width,reduced],
  );

  useEffect(() => {
    const surface = interactionRef.current;
    if (!surface) return;
    const allowPinchOnly = (event: WheelEvent) => {
      // Trackpad pinch emits ctrl+wheel; plain scroll should reach the parent page.
      if (!event.ctrlKey) event.stopImmediatePropagation();
    };
    surface.addEventListener('wheel', allowPinchOnly, { capture: true, passive: true });
    return () => surface.removeEventListener('wheel', allowPinchOnly, true);
  }, []);

  const handleNodeClick = useCallback(
    (node: NodeObject<PaperNode>) => {
      const nid = String(node.id ?? '');
      const now = Date.now();
      if (lastClickRef.current.id === nid && now - lastClickRef.current.t < 280) {
        if (clickTimerRef.current) {
          window.clearTimeout(clickTimerRef.current);
          clickTimerRef.current = null;
        }
        onOpenNode(node as PaperNode);
        lastClickRef.current = { id: '', t: 0 };
        return;
      }
      lastClickRef.current = { id: nid, t: now };
      if (clickTimerRef.current) window.clearTimeout(clickTimerRef.current);
      clickTimerRef.current = window.setTimeout(() => {
        onFocus(nid);
        // A repeated click on the active node should still restore its focused view.
        if (nid === focusId) focusNode(node as PaperNode);
        const fg = fgRef.current;
        if (fg && node.x !== undefined && node.y !== undefined) {
          const p = fg.graph2ScreenCoords(node.x, node.y);
          onSelectNode(node as PaperNode, { x: p.x, y: p.y });
        } else {
          onSelectNode(node as PaperNode);
        }
      }, 220);
    },
    [focusId, focusNode, onFocus, onSelectNode, onOpenNode],
  );

  useEffect(() => {
    const fg=fgRef.current;
    if(!fg) return;
    const scale = Math.min(width / 920, height / 380, 1.12);
    const spacing = width < 600 ? unit * .77 : scale;
    const hubLink = 'cat-general|hub-medical|similar';
    const length = (l: PaperLink) => {
      if (linkKey(l) === hubLink) return 218 * spacing;
      if (l.type === 'extends') return 112 * spacing;
      return (linkKey(l).startsWith('hub-medical|') ? 153 : 112) * spacing;
    };
    fg.d3Force('center', null);
    fg.d3Force('charge')?.strength(-410 * spacing ** 2);
    fg.d3Force('link')?.strength((l:PaperLink) => l.type === 'extends' ? .08 : .55).distance(length);
    // A shared, weak pull toward the canvas centre leaves the clusters free to rotate.
    fg.d3Force('x',forceX<PaperNode>(0).strength(width < 600 ? .047 : .012));
    fg.d3Force('y',forceY<PaperNode>(0).strength(width < 600 ? .016 : .06));
    fg.d3Force('collide',forceCollide<PaperNode>(n => n.role === 'paper'
      ? Math.max(24, 37 * unit) : radius(n,unit) + 6).iterations(3));
    for (const n of graphData.nodes) {
      [n.x,n.y] = seedPosition(n,width,height);
      n.vx = n.vy = 0;
    }
    fg.d3Force('bounds', () => {
      for (const n of graphData.nodes) {
        if (n.x == null || n.y == null) continue;
        const paper = n.role === 'paper';
        const pad = radius(n,unit) + 8;
        const dx = width/2 - (paper ? Math.max(10,unit*13)*(n.shortLabel?.length ?? 8)*.34+6 : pad);
        const dy = height/2 - pad;
        const controls = n.y < 132-height/2+pad ? 50 : 0;
        n.x = Math.max(-dx, Math.min(dx-controls, n.x));
        n.y = Math.max(-dy, Math.min(dy-(paper ? 17 : 0), n.y));
      }
    });
    fg.d3ReheatSimulation();
  },[width,height,unit,graphData,resetTick]);

  useEffect(()=>{
    if(focusId) return;
    fgRef.current?.centerAt(0,0,reduced?0:280);
    fgRef.current?.zoom(1,reduced?0:280);
  },[focusId,resetTick,width,height,reduced]);

  useEffect(() => {
    if (!focusId) return;
    const fg = fgRef.current;
    const node = graphData.nodes.find((candidate) => candidate.id === focusId);
    if (!fg || node?.x === undefined || node.y === undefined) return;
    const timer = window.setTimeout(() => focusNode(node), 80);
    return () => window.clearTimeout(timer);
  }, [focusId, focusNode, graphData.nodes]);

  useEffect(() => {
    if (!zoomRequest.sequence) return;
    const fg = fgRef.current;
    if (!fg) return;
    const multiplier = zoomRequest.direction === 'in' ? 1.24 : 0.8;
    const nextZoom = Math.min(3.1, Math.max(0.72, fg.zoom() * multiplier));
    fg.zoom(nextZoom, 220);
  }, [zoomRequest]);

  return (
    <div className="force-graph" ref={interactionRef}>
    <ForceGraph2D
      ref={fgRef}
      graphData={graphData}
      backgroundColor="#ffffff"
      width={width}
      height={height}
      nodeId="id"
      linkSource="source"
      linkTarget="target"
      cooldownTicks={160}
      warmupTicks={0}
      d3VelocityDecay={0.32}
      minZoom={0.72}
      maxZoom={3.1}
      nodeLabel={() => ''}
      nodeCanvasObjectMode={() => 'replace'}
      nodeCanvasObject={(n,ctx)=>drawNode(n,ctx,unit,n.id===active,!!active&&!hi.neighborIds.has(n.id))}
      nodePointerAreaPaint={(n,color,ctx)=>drawNode(n,ctx,unit,false,false,color)}
      onNodeHover={n=>setHover(n?.id??null)}
      linkColor={l=>hi.highlightLinkKeys.has(linkKey(l))?'#598ce0':active?'#e2e9f2':l.type==='extends'?'#a390cf':'#b3c7e0'}
      linkLineDash={l=>l.type==='extends'?[4,4]:linkKey(l)==='cat-general|hub-medical|similar'?[7,5]:null}
      linkWidth={l=>hi.highlightLinkKeys.has(linkKey(l))?2.2:1.5}
      linkDirectionalParticles={l=>!reduced && hi.highlightLinkKeys.has(linkKey(l))?2:0}
      linkDirectionalParticleWidth={3}
      linkDirectionalParticleSpeed={.006}
      onNodeClick={handleNodeClick}
      onNodeDrag={() => fgRef.current?.d3ReheatSimulation()}
      onNodeDragEnd={node => {
        delete node.fx;
        delete node.fy;
        fgRef.current?.d3ReheatSimulation();
      }}
      onBackgroundClick={() => {
        if (clickTimerRef.current) {
          window.clearTimeout(clickTimerRef.current);
          clickTimerRef.current = null;
        }
        onFocus(null);
        onSelectNode(null);
      }}
      enableNodeDrag
      enableZoomInteraction
      enablePanInteraction
    />
    </div>
  );
}
