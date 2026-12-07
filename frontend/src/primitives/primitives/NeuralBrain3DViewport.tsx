import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type {
  AgentEdgeDef,
  AgentNodeDef,
  AgentNodeStatus,
  EdgeType,
  EphemeralSubagentDef,
} from '../../types/paymex';

interface NeuralBrain3DViewportProps {
  agents: AgentNodeDef[];
  edges: AgentEdgeDef[];
  ephemeralSubagents: EphemeralSubagentDef[];
  activeSubagentIds?: string[];
  nodeStatuses?: Record<string, AgentNodeStatus>;
  selectedAgentId: string | null;
  onSelectAgent: (agentId: string | null) => void;
  reducedMotion?: boolean;
  onToggleReducedMotion?: () => void;
  replayStepIndex?: number | null;
  onTriggerReplay?: () => void;
  height?: number;
}

const STATUS_COLORS: Record<string, number> = {
  idle: 0x38bdf8,
  analyzing: 0x00d4ff,
  delegating: 0x8b5cf6,
  verifying: 0x10b981,
  critiquing: 0xf59e0b,
  waiting_hitl: 0xf97316,
  completed: 0x34d399,
  blocked: 0xef4444,
  error: 0xdc2626,
};

const EDGE_COLORS: Record<EdgeType, number> = {
  datos: 0x00d4ff,
  control: 0x8b5cf6,
  validacion: 0x10b981,
  dependencia: 0xf59e0b,
  delegacion: 0xd946ef,
};

type BrainMode = 'orchestrator' | 'explain' | 'audit';

export const NeuralBrain3DViewport: React.FC<NeuralBrain3DViewportProps> = ({
  agents,
  edges,
  ephemeralSubagents,
  activeSubagentIds = [],
  nodeStatuses = {},
  selectedAgentId,
  onSelectAgent,
  reducedMotion = false,
  onToggleReducedMotion,
  replayStepIndex = null,
  onTriggerReplay,
  height = 500,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [webglError, setWebglError] = useState<string | null>(null);
  const [autoRotate, setAutoRotate] = useState<boolean>(true);
  const [brainMode, setBrainMode] = useState<BrainMode>('orchestrator');
  const [hoveredInfo, setHoveredInfo] = useState<{
    id: string;
    name: string;
    status: string;
    task: string;
    x: number;
    y: number;
  } | null>(null);

  const controlsRef = useRef<OrbitControls | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const targetCamPosRef = useRef<THREE.Vector3 | null>(null);
  const targetLookAtRef = useRef<THREE.Vector3 | null>(null);
  const autoRotateRef = useRef<boolean>(autoRotate);
  const reducedMotionRef = useRef<boolean>(reducedMotion);
  const selectedRef = useRef<string | null>(selectedAgentId);
  const onSelectRef = useRef(onSelectAgent);

  useEffect(() => {
    autoRotateRef.current = autoRotate;
    if (controlsRef.current) {
      controlsRef.current.autoRotate = autoRotate && !reducedMotion;
    }
  }, [autoRotate, reducedMotion]);

  useEffect(() => {
    reducedMotionRef.current = reducedMotion;
    if (controlsRef.current) {
      controlsRef.current.autoRotate = autoRotateRef.current && !reducedMotion;
    }
  }, [reducedMotion]);

  useEffect(() => {
    selectedRef.current = selectedAgentId;
  }, [selectedAgentId]);

  useEffect(() => {
    onSelectRef.current = onSelectAgent;
  }, [onSelectAgent]);

  // Camera presets
  const setCameraPreset = (pos: [number, number, number], target: [number, number, number] = [0, 0.3, 0]) => {
    targetCamPosRef.current = new THREE.Vector3(...pos);
    targetLookAtRef.current = new THREE.Vector3(...target);
  };

  const resetBrainView = () => {
    onSelectAgent(null);
    setCameraPreset([0, 3.0, 12.8], [0, 0.3, 0]);
  };

  // Focus camera gently when selectedAgentId changes
  useEffect(() => {
    if (!selectedAgentId) return;
    const found = agents.find((a) => a.id === selectedAgentId);
    if (found) {
      const [x, y, z] = found.pos;
      const offset = new THREE.Vector3(x, y, z).normalize().multiplyScalar(4.2);
      if (offset.length() < 1) offset.set(0, 1.4, 4.2);
      targetCamPosRef.current = new THREE.Vector3(x + offset.x, y + 1.0, z + offset.z);
      targetLookAtRef.current = new THREE.Vector3(x, y, z);
    }
  }, [selectedAgentId, agents]);

  const connectedSet = useMemo(() => {
    const s = new Set<string>();
    if (!selectedAgentId) return s;
    s.add(selectedAgentId);
    edges.forEach((e) => {
      if (e.source === selectedAgentId) s.add(e.target);
      if (e.target === selectedAgentId) s.add(e.source);
    });
    return s;
  }, [selectedAgentId, edges]);

  // Three.js scene lifecycle
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    } catch (err) {
      queueMicrotask(() => setWebglError(`WebGL no disponible en este dispositivo: ${String(err)}`));
      return;
    }

    const width = el.clientWidth || 720;
    const h = el.clientHeight || height;
    renderer.setSize(width, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x04070f, 1);
    el.innerHTML = '';
    el.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x04070f, 0.036);

    const camera = new THREE.PerspectiveCamera(46, width / h, 0.1, 100);
    camera.position.set(0, 3.0, 12.8);
    cameraRef.current = camera;

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = true;
    controls.minDistance = 3.2;
    controls.maxDistance = 22.0;
    controls.autoRotate = autoRotateRef.current && !reducedMotionRef.current;
    controls.autoRotateSpeed = 0.75;
    controlsRef.current = controls;

    // Pause automatic 360° orbit immediately on user drag/zoom
    const pauseAutoRotate = () => {
      if (autoRotateRef.current) {
        setAutoRotate(false);
      }
      targetCamPosRef.current = null;
      targetLookAtRef.current = null;
    };
    controls.addEventListener('start', pauseAutoRotate);

    // Dual anatomical cerebral hemisphere hulls (Left: Signals/Creators · Right: Sourcing/Finance · Core: Thalamic Orchestrator)
    const cortexGroup = new THREE.Group();
    const createHemi = (xOffset: number, tiltZ: number, tintHex: number) => {
      const geo = new THREE.IcosahedronGeometry(3.25, 2);
      const wireGeo = new THREE.WireframeGeometry(geo);
      const wireMat = new THREE.LineBasicMaterial({ color: tintHex, transparent: true, opacity: 0.22 });
      const wire = new THREE.LineSegments(wireGeo, wireMat);
      wire.scale.set(0.86, 0.96, 1.38);
      wire.position.set(xOffset, 0.25, 0);
      wire.rotation.z = tiltZ;

      const shellMat = new THREE.MeshBasicMaterial({
        color: tintHex,
        transparent: true,
        opacity: 0.035,
        depthWrite: false,
      });
      const shell = new THREE.Mesh(geo, shellMat);
      shell.scale.set(0.84, 0.94, 1.36);
      shell.position.set(xOffset, 0.25, 0);
      shell.rotation.z = tiltZ;
      cortexGroup.add(wire);
      cortexGroup.add(shell);
    };
    createHemi(-1.75, 0.08, 0x00d4ff);
    createHemi(1.75, -0.08, 0x8b5cf6);

    // Corpus callosum neural bridge + basal orbital telemetry ring
    const ringGeo = new THREE.RingGeometry(4.75, 4.82, 72);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x00d4ff, side: THREE.DoubleSide, transparent: true, opacity: 0.16 });
    const ringMesh = new THREE.Mesh(ringGeo, ringMat);
    ringMesh.rotation.x = Math.PI / 2;
    ringMesh.position.y = -2.75;
    cortexGroup.add(ringMesh);

    const innerRingGeo = new THREE.TorusGeometry(1.18, 0.015, 8, 64);
    const innerRingMat = new THREE.MeshBasicMaterial({ color: 0x8b5cf6, transparent: true, opacity: 0.35 });
    const innerRing = new THREE.Mesh(innerRingGeo, innerRingMat);
    innerRing.rotation.x = Math.PI / 2.2;
    cortexGroup.add(innerRing);
    scene.add(cortexGroup);

    // Sprite label generator for anchor hub nodes (crisp BigTech telemetry typography)
    const labelSprites: THREE.Sprite[] = [];
    const makeNodeLabel = (text: string, colorHex: string, worldPos: THREE.Vector3, yLift = 0.42) => {
      const canvas = document.createElement('canvas');
      canvas.width = 256;
      canvas.height = 64;
      const ctx2d = canvas.getContext('2d');
      if (!ctx2d) return;
      ctx2d.fillStyle = 'rgba(4, 7, 15, 0.82)';
      ctx2d.strokeStyle = colorHex;
      ctx2d.lineWidth = 3;
      ctx2d.beginPath();
      ctx2d.roundRect(14, 10, 228, 44, 10);
      ctx2d.fill();
      ctx2d.stroke();
      ctx2d.fillStyle = '#F8FAFC';
      ctx2d.font = 'bold 24px "JetBrains Mono", monospace';
      ctx2d.textAlign = 'center';
      ctx2d.textBaseline = 'middle';
      ctx2d.fillText(text, 128, 33);

      const tex = new THREE.CanvasTexture(canvas);
      tex.needsUpdate = true;
      const sMat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false });
      const sprite = new THREE.Sprite(sMat);
      sprite.position.set(worldPos.x, worldPos.y + yLift, worldPos.z);
      sprite.scale.set(1.22, 0.31, 1);
      scene.add(sprite);
      labelSprites.push(sprite);
    };

    // Lights
    scene.add(new THREE.AmbientLight(0xcbd5e1, 0.9));
    const keyLight = new THREE.PointLight(0x00d4ff, 2.4, 30);
    keyLight.position.set(6, 7, 8);
    scene.add(keyLight);
    const fillLight = new THREE.PointLight(0x8b5cf6, 1.7, 26);
    fillLight.position.set(-7, -3, -6);
    scene.add(fillLight);

    // Agent Nodes
    const nodeMeshes: Map<string, THREE.Mesh> = new Map();
    const haloMeshes: Map<string, THREE.Mesh> = new Map();
    const pickTargets: THREE.Mesh[] = [];
    const metaByMesh = new Map<THREE.Object3D, { id: string; name: string; status: string; task: string }>();

    const sphereGeo = new THREE.SphereGeometry(0.21, 24, 24);
    const coreGeo = new THREE.OctahedronGeometry(0.42, 1);
    const haloGeo = new THREE.SphereGeometry(0.32, 16, 16);
    const KEY_LABELED_HUBS = new Set(['AG-00', 'AG-01', 'AG-12', 'AG-19', 'AG-21', 'AG-25', 'AG-30', 'AG-31', 'AG-32']);

    agents.forEach((ag) => {
      const status = (nodeStatuses[ag.id] ?? ag.status) as string;
      const colorHex = STATUS_COLORS[status] ?? 0x38bdf8;
      const isCore = ag.id === 'AG-00';
      const mat = new THREE.MeshStandardMaterial({
        color: colorHex,
        emissive: colorHex,
        emissiveIntensity: isCore ? 0.65 : 0.35,
        roughness: 0.25,
        metalness: 0.55,
        transparent: true,
        opacity: 1.0,
      });
      const mesh = new THREE.Mesh(isCore ? coreGeo : sphereGeo, mat);
      mesh.position.set(ag.pos[0], ag.pos[1], ag.pos[2]);
      scene.add(mesh);
      nodeMeshes.set(ag.id, mesh);
      pickTargets.push(mesh);
      metaByMesh.set(mesh, {
        id: ag.id,
        name: ag.name,
        status,
        task: ag.current_task,
      });

      const haloMat = new THREE.MeshBasicMaterial({
        color: colorHex,
        transparent: true,
        opacity: isCore ? 0.24 : 0.12,
        wireframe: isCore,
      });
      const halo = new THREE.Mesh(haloGeo, haloMat);
      halo.position.copy(mesh.position);
      halo.scale.setScalar(isCore ? 1.55 : 1.12);
      scene.add(halo);
      haloMeshes.set(ag.id, halo);

      if (KEY_LABELED_HUBS.has(ag.id)) {
        makeNodeLabel(ag.id, `#${colorHex.toString(16).padStart(6, '0')}`, mesh.position, isCore ? 0.62 : 0.40);
      }
    });

    // Ephemeral Deep Agents satellite nodes
    const subGeo = new THREE.TetrahedronGeometry(0.15, 0);
    ephemeralSubagents.forEach((sub) => {
      const isActive = activeSubagentIds.includes(sub.id);
      const col = isActive ? 0xd946ef : 0x475569;
      const mat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: isActive ? 0.85 : 0.12,
        transparent: true,
        opacity: isActive ? 0.98 : 0.35,
      });
      const mesh = new THREE.Mesh(subGeo, mat);
      mesh.position.set(sub.pos[0], sub.pos[1], sub.pos[2]);
      scene.add(mesh);
      pickTargets.push(mesh);
      metaByMesh.set(mesh, {
        id: sub.id,
        name: `${sub.name} (Deep Subagent)`,
        status: isActive ? 'delegating' : 'idle',
        task: `Subagente efímero vinculado a ${sub.parent}`,
      });

      if (sub.id === 'SUB-WEB-INT' && isActive) {
        makeNodeLabel('SUB-WEB-INT (Tavily)', '#D946EF', mesh.position, 0.34);
      }

      // Link to parent via gentle curved axon
      const parentAg = agents.find((a) => a.id === sub.parent);
      if (parentAg) {
        const pStart = new THREE.Vector3(...parentAg.pos);
        const pEnd = new THREE.Vector3(...sub.pos);
        const mid = pStart.clone().add(pEnd).multiplyScalar(0.5);
        mid.y += 0.35;
        const bez = new THREE.QuadraticBezierCurve3(pStart, mid, pEnd);
        const lineGeo = new THREE.BufferGeometry().setFromPoints(bez.getPoints(16));
        const lineMat = new THREE.LineBasicMaterial({
          color: 0xd946ef,
          transparent: true,
          opacity: isActive ? 0.72 : 0.15,
        });
        scene.add(new THREE.Line(lineGeo, lineMat));
      }
    });

    // 5 Link Types between Base Agents via curved QuadraticBezier neural tracts + Pulse Particles
    const edgeObjects: Array<{ line: THREE.Line; edge: AgentEdgeDef; curve: THREE.QuadraticBezierCurve3 }> = [];
    const pulseSpheres: Array<{ mesh: THREE.Mesh; curve: THREE.QuadraticBezierCurve3; speed: number; offset: number }> = [];
    const pulseGeo = new THREE.SphereGeometry(0.055, 8, 8);

    const posMap = new Map(agents.map((a) => [a.id, new THREE.Vector3(...a.pos)]));
    edges.forEach((edge, idx) => {
      const p1 = posMap.get(edge.source);
      const p2 = posMap.get(edge.target);
      if (!p1 || !p2) return;
      const colorHex = EDGE_COLORS[edge.type] ?? 0x00d4ff;
      const mid = p1.clone().add(p2).multiplyScalar(0.5);
      const dist = p1.distanceTo(p2);
      // Bow cross-hemisphere axons gently upward for organic neural tract feel
      mid.y += Math.min(0.85, dist * 0.13);
      const curve = new THREE.QuadraticBezierCurve3(p1, mid, p2);
      const geo = new THREE.BufferGeometry().setFromPoints(curve.getPoints(18));
      const mat = new THREE.LineBasicMaterial({
        color: colorHex,
        transparent: true,
        opacity: 0.24,
      });
      const line = new THREE.Line(geo, mat);
      scene.add(line);
      edgeObjects.push({ line, edge, curve });

      // Pulse particle ONLY when active or replay or delegating
      const srcStatus = nodeStatuses[edge.source];
      const isEdgeActive =
        (srcStatus && srcStatus !== 'idle') ||
        (replayStepIndex !== null && idx % 6 === replayStepIndex % 6);
      if (isEdgeActive && !reducedMotionRef.current) {
        const pMat = new THREE.MeshBasicMaterial({ color: colorHex });
        const pMesh = new THREE.Mesh(pulseGeo, pMat);
        scene.add(pMesh);
        pulseSpheres.push({ mesh: pMesh, curve, speed: 0.45 + (idx % 3) * 0.15, offset: (idx * 0.17) % 1 });
      }
    });

    // Raycaster for hover + click
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    const getHitMeta = (clientX: number, clientY: number) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(pickTargets, false);
      if (hits.length > 0) {
        return {
          meta: metaByMesh.get(hits[0].object) ?? null,
          relX: clientX - rect.left,
          relY: clientY - rect.top,
        };
      }
      return { meta: null, relX: 0, relY: 0 };
    };

    const onPointerMove = (ev: PointerEvent) => {
      const { meta, relX, relY } = getHitMeta(ev.clientX, ev.clientY);
      if (meta) {
        renderer.domElement.style.cursor = 'pointer';
        setHoveredInfo({ ...meta, x: relX, y: relY });
      } else {
        renderer.domElement.style.cursor = 'grab';
        setHoveredInfo(null);
      }
    };

    let downPos = { x: 0, y: 0 };
    const onPointerDown = (ev: PointerEvent) => {
      downPos = { x: ev.clientX, y: ev.clientY };
    };
    const onPointerUp = (ev: PointerEvent) => {
      const dist = Math.hypot(ev.clientX - downPos.x, ev.clientY - downPos.y);
      if (dist > 6) return; // Dragged camera, not a click
      const { meta } = getHitMeta(ev.clientX, ev.clientY);
      if (meta && meta.id.startsWith('AG-')) {
        onSelectRef.current(meta.id);
      }
    };
    const onDoubleClick = () => {
      onSelectRef.current(null);
      targetCamPosRef.current = new THREE.Vector3(0, 2.4, 10.6);
      targetLookAtRef.current = new THREE.Vector3(0, 0.3, 0);
    };

    renderer.domElement.addEventListener('pointermove', onPointerMove);
    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointerup', onPointerUp);
    renderer.domElement.addEventListener('dblclick', onDoubleClick);

    const onResize = () => {
      if (!el) return;
      const w = el.clientWidth || 720;
      const hh = el.clientHeight || height;
      camera.aspect = w / hh;
      camera.updateProjectionMatrix();
      renderer.setSize(w, hh);
    };
    window.addEventListener('resize', onResize);

    // Animation loop
    let animId = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      animId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      // Smooth camera transition to preset / selected node
      if (targetCamPosRef.current && targetLookAtRef.current) {
        camera.position.lerp(targetCamPosRef.current, 0.08);
        controls.target.lerp(targetLookAtRef.current, 0.08);
        if (camera.position.distanceTo(targetCamPosRef.current) < 0.05) {
          targetCamPosRef.current = null;
          targetLookAtRef.current = null;
        }
      }

      // Subtle cortical pulse on inner thalamic ring
      if (!reducedMotionRef.current) {
        innerRing.rotation.z = t * 0.25;
      }

      // Highlight selected node & connected edges dynamically
      const sel = selectedRef.current;
      nodeMeshes.forEach((mesh, id) => {
        const mat = mesh.material as THREE.MeshStandardMaterial;
        const halo = haloMeshes.get(id);
        if (sel) {
          const isConn =
            id === sel ||
            edges.some((e) => (e.source === sel && e.target === id) || (e.target === sel && e.source === id));
          mat.opacity = isConn ? 1.0 : 0.22;
          mat.emissiveIntensity = id === sel ? 1.15 : isConn ? 0.55 : 0.08;
          if (halo) {
            (halo.material as THREE.MeshBasicMaterial).opacity = id === sel ? 0.42 : isConn ? 0.16 : 0.03;
          }
        } else {
          mat.opacity = 1.0;
          mat.emissiveIntensity = id === 'AG-00' ? 0.72 : 0.36;
        }
      });

      edgeObjects.forEach(({ line, edge }) => {
        const lMat = line.material as THREE.LineBasicMaterial;
        if (sel) {
          const related = edge.source === sel || edge.target === sel;
          lMat.opacity = related ? 0.92 : 0.06;
        } else if (brainMode === 'audit') {
          lMat.opacity = edge.type === 'validacion' || edge.type === 'control' ? 0.72 : 0.12;
        } else {
          lMat.opacity = 0.26;
        }
      });

      // Animate signal pulses along active curved fibers
      if (!reducedMotionRef.current) {
        pulseSpheres.forEach((p) => {
          const u = (t * p.speed + p.offset) % 1;
          p.curve.getPoint(u, p.mesh.position);
        });
      }

      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', onResize);
      controls.removeEventListener('start', pauseAutoRotate);
      renderer.domElement.removeEventListener('pointermove', onPointerMove);
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      renderer.domElement.removeEventListener('dblclick', onDoubleClick);
      labelSprites.forEach((sp) => {
        sp.material.map?.dispose();
        sp.material.dispose();
      });
      controls.dispose();
      renderer.dispose();
    };
  }, [agents, edges, ephemeralSubagents, activeSubagentIds, nodeStatuses, replayStepIndex, brainMode, height]);

  const selectedAgent = useMemo(
    () => agents.find((a) => a.id === selectedAgentId) ?? null,
    [agents, selectedAgentId],
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      {/* 3D Brain Camera & Mode Controls Bar */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 6,
          padding: '6px 8px',
          background: 'var(--bg-inset)',
          border: '1px solid var(--border-hairline)',
          borderRadius: 4,
        }}
      >
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
          <button type="button" className="btn btn-sm" onClick={resetBrainView}>
            Centrar cerebro
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setCameraPreset([0, 1.5, 13.4])}>
            Vista frontal
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setCameraPreset([13.4, 1.6, 0.2])}>
            Vista lateral
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setCameraPreset([0, 14.2, 0.6])}>
            Vista superior
          </button>
          <button
            type="button"
            className={`btn btn-sm ${autoRotate ? 'btn-primary' : ''}`}
            onClick={() => setAutoRotate((v) => !v)}
          >
            Vista 360° automática: {autoRotate ? 'ON' : 'PAUSA'}
          </button>
          {selectedAgentId && (
            <button type="button" className="btn btn-sm btn-primary" onClick={resetBrainView}>
              Volver al orquestador
            </button>
          )}
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
          {onTriggerReplay && (
            <button type="button" className="btn btn-sm btn-emerald" onClick={onTriggerReplay}>
              Reproducir corrida paso a paso
            </button>
          )}
          <button
            type="button"
            className={`btn btn-sm ${brainMode === 'explain' ? 'btn-primary' : ''}`}
            onClick={() => setBrainMode((m) => (m === 'explain' ? 'orchestrator' : 'explain'))}
          >
            Modo explicación
          </button>
          <button
            type="button"
            className={`btn btn-sm ${brainMode === 'audit' ? 'btn-amber' : ''}`}
            onClick={() => setBrainMode((m) => (m === 'audit' ? 'orchestrator' : 'audit'))}
          >
            Modo auditoría
          </button>
          {onToggleReducedMotion && (
            <button
              type="button"
              className={`btn btn-sm ${reducedMotion ? 'btn-primary' : ''}`}
              onClick={onToggleReducedMotion}
            >
              Reducir movimiento
            </button>
          )}
        </div>
      </div>

      {/* Mode Explanation / Audit Callout */}
      {brainMode === 'explain' && (
        <div
          style={{
            padding: '7px 10px',
            background: 'rgba(0,212,255,0.08)',
            border: '1px solid rgba(0,212,255,0.3)',
            borderRadius: 4,
            fontSize: 11.5,
          }}
        >
          <strong>Anatomía 3D Pay Mex:</strong> Izquierda (Capa A/B: Señales México + Influencers/Comentarios) · Centro (Capa C: Entidad, Score, Pronóstico, Hipótesis) · Derecha (Capa D/E: Sourcing Asia, Landed Cost, Gate &lt;30d, Tiendas) · Capa Superior (AG-31 Verificador + AG-32 Aprendizaje) · Satélites Magenta (Subagentes Efímeros Deep Agents).
        </div>
      )}
      {brainMode === 'audit' && (
        <div
          style={{
            padding: '7px 10px',
            background: 'rgba(245,158,11,0.09)',
            border: '1px solid rgba(245,158,11,0.35)',
            borderRadius: 4,
            fontSize: 11.5,
            color: '#FDE68A',
          }}
        >
          <strong>Modo Auditoría Activo:</strong> Resaltando exclusivamente aristas de <code>validacion</code> (esmeralda) y <code>control</code> (violeta) hacia AG-31 Sentinel y AG-30 HITL.
        </div>
      )}

      {/* WebGL Canvas Container */}
      <div
        style={{
          position: 'relative',
          height,
          borderRadius: 6,
          border: '1px solid var(--border-strong)',
          overflow: 'hidden',
          background: '#04070F',
        }}
      >
        {webglError ? (
          <div style={{ padding: 24, color: '#FBBF24' }}>
            <strong>Fallback de visualización (sin WebGL):</strong> {webglError}
            <div style={{ marginTop: 12, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {agents.slice(0, 12).map((a) => (
                <button key={a.id} type="button" className="btn btn-sm" onClick={() => onSelectAgent(a.id)}>
                  {a.id} · {a.name}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div ref={containerRef} style={{ width: '100%', height: '100%', touchAction: 'none' }} />
        )}

        {/* Legend Overlay */}
        <div
          style={{
            position: 'absolute',
            left: 10,
            bottom: 10,
            display: 'flex',
            flexWrap: 'wrap',
            gap: 8,
            padding: '5px 8px',
            background: 'rgba(8, 13, 26, 0.88)',
            border: '1px solid var(--border-hairline)',
            borderRadius: 4,
            fontSize: 10.5,
            pointerEvents: 'none',
          }}
        >
          <span><span style={{ color: '#00D4FF' }}>●</span> datos</span>
          <span><span style={{ color: '#8B5CF6' }}>●</span> control</span>
          <span><span style={{ color: '#10B981' }}>●</span> validación</span>
          <span><span style={{ color: '#F59E0B' }}>●</span> dependencia</span>
          <span><span style={{ color: '#D946EF' }}>●</span> delegación DeepAgents</span>
          <span className="mono" style={{ color: 'var(--text-muted)' }}>
            {selectedAgent ? `Foco: ${selectedAgent.id} (${connectedSet.size - 1} vínculos)` : 'Arrastrar 360° · Scroll zoom · Doble clic recentrar'}
          </span>
        </div>

        {/* Hover Tooltip */}
        {hoveredInfo && (
          <div
            style={{
              position: 'absolute',
              left: Math.min(hoveredInfo.x + 14, 460),
              top: Math.max(hoveredInfo.y - 12, 10),
              padding: '7px 10px',
              background: 'rgba(8, 13, 26, 0.96)',
              border: '1px solid var(--cyan)',
              borderRadius: 4,
              pointerEvents: 'none',
              maxWidth: 280,
              zIndex: 10,
            }}
          >
            <div className="mono" style={{ fontSize: 11, color: 'var(--cyan)', fontWeight: 700 }}>
              {hoveredInfo.id} · {hoveredInfo.status.toUpperCase()}
            </div>
            <div style={{ fontWeight: 600, fontSize: 12 }}>{hoveredInfo.name}</div>
            <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>{hoveredInfo.task}</div>
          </div>
        )}
      </div>
    </div>
  );
};
