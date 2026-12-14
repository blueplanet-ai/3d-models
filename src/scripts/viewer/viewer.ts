// The exhibit viewer: one Three.js scene with three modes.
//   Explore  - orbit the finished model; numbered hotspots fly the camera to a feature.
//   Inside   - pick a part to highlight it; the rest turns to glass (X-ray) or is sliced away (Cutaway).
//   Timeline - step through construction phases from the model's timeline.json.
// Parts, hotspots and timeline objects are found by object name, as named in Blender.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { addBayEnvironment } from './environments';
import { createTimeline, type Timeline } from './timeline';

type Vec3 = [number, number, number];
export interface View { position: Vec3; target: Vec3 }
export interface ViewerConfig {
  model: string; // URL of the GLB
  assetBase: string; // URL of the model's asset folder, ending in /
  timeline: boolean;
  environment: 'studio' | 'bay';
  view?: View;
  hide: string[];
  insideHide: string[];
  cutAxis?: 'x' | 'y' | 'z';
  parts: { name: string; note?: string; match: string[] }[];
  hotspots: { label: string; text: string; object: string }[];
}
type Mode = 'explore' | 'inside' | 'timeline';

const CAMERA_MOVE_SECONDS = 1.4;
const HIGHLIGHT = new THREE.Color('#ff6a33');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

const startsWithAny = (name: string, prefixes: string[]) => prefixes.some(p => name.startsWith(p));

function ghostMaterial() {
  // Fresnel "glass": faces seen edge-on glow, faces seen head-on almost vanish.
  return new THREE.ShaderMaterial({
    uniforms: { color: { value: new THREE.Color('#9ec5ff') }, opacity: { value: 0.35 } },
    vertexShader: /* glsl */ `
      varying vec3 vNormal;
      varying vec3 vView;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 color;
      uniform float opacity;
      varying vec3 vNormal;
      varying vec3 vView;
      void main() {
        float rim = 1.0 - abs(dot(normalize(vNormal), normalize(vView)));
        gl_FragColor = vec4(color, opacity * (0.06 + 0.94 * rim * rim));
      }`,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
}

export async function createViewer(root: HTMLElement, config: ViewerConfig) {
  const $ = <T extends HTMLElement = HTMLElement>(sel: string) => root.querySelector(sel) as T;
  const stage = $('[data-stage]');
  const status = $('[data-status]');
  const labelLayer = $('[data-labels]');

  // --- Renderer, camera, controls ---
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.localClippingEnabled = true;
  renderer.domElement.className = 'gl';
  stage.prepend(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, 0.5, 4000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;

  const resize = () => {
    const { width, height } = stage.getBoundingClientRect();
    renderer.setSize(width, height, false);
    camera.aspect = width / Math.max(height, 1);
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(stage);
  resize();

  let env: { update?: (camera: THREE.Camera) => void } = {};
  if (config.environment === 'bay') {
    env = addBayEnvironment(scene, renderer);
    controls.maxPolarAngle = Math.PI * 0.49;
  } else {
    scene.background = new THREE.Color('#12151c');
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    const key = new THREE.DirectionalLight(0xffffff, 2);
    key.position.set(3, 5, 4);
    scene.add(key);
  }

  // --- Model ---
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const gltf: GLTF = await loader.loadAsync(config.model, e => {
    if (e.total) status.textContent = `Loading the model… ${Math.round((e.loaded / e.total) * 100)}%`;
  });
  scene.add(gltf.scene);

  // The name Blender gave an object. The loader also names the extra nodes that compression adds
  // (after their mesh, which can be shared between objects), so read names from the file itself.
  const fileNodes = gltf.parser.json.nodes as { name?: string }[];
  const fileName = (o: THREE.Object3D) => {
    const index = gltf.parser.associations.get(o)?.nodes;
    return index === undefined ? '' : fileNodes[index].name ?? '';
  };
  const blenderName = (obj: THREE.Object3D) => {
    for (let o: THREE.Object3D | null = obj; o && o !== gltf.scene; o = o.parent) if (fileName(o)) return fileName(o);
    return '';
  };

  const meshes: THREE.Mesh[] = [];
  gltf.scene.traverse(o => {
    if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
  });
  const original = new Map(meshes.map(m => [m, m.material]));
  const nameOf = new Map(meshes.map(m => [m, blenderName(m)]));
  const partOf = new Map(meshes.map(m => [m, config.parts.findIndex(p => startsWithAny(nameOf.get(m)!, p.match))]));

  // Objects named in Blender, for hide lists: hiding a parent hides its meshes.
  const named: THREE.Object3D[] = [];
  gltf.scene.traverse(o => { if (fileName(o)) named.push(o); });

  const timeline: Timeline | null = config.timeline
    ? await createTimeline({ root, gltf, scene, assetBase: config.assetBase, moveCamera: (v, instant) => moveCamera(v, instant) })
    : null;

  // --- Camera moves ---
  let move: null | { t: number; fromP: THREE.Vector3; fromT: THREE.Vector3; toP: THREE.Vector3; toT: THREE.Vector3 } = null;
  controls.addEventListener('start', () => { move = null; });

  const toVector = (v: Vec3 | THREE.Vector3) => (Array.isArray(v) ? new THREE.Vector3(...v) : v.clone());
  function moveCamera(view: { position: Vec3 | THREE.Vector3; target: Vec3 | THREE.Vector3 }, instant = reducedMotion.matches) {
    const toP = toVector(view.position);
    const toT = toVector(view.target);
    if (instant) {
      camera.position.copy(toP);
      controls.target.copy(toT);
      move = null;
    } else {
      move = { t: 0, fromP: camera.position.clone(), fromT: controls.target.clone(), toP, toT };
    }
  }

  const box = new THREE.Box3();
  const boxOf = (objects: THREE.Object3D[]) => {
    box.makeEmpty();
    for (const o of objects) box.expandByObject(o);
    return box.clone();
  };

  /** Fly to frame a box, keeping the current viewing direction. */
  function frame(b: THREE.Box3, margin = 1.4) {
    const center = b.getCenter(new THREE.Vector3());
    const radius = b.getBoundingSphere(new THREE.Sphere()).radius;
    const dist = (radius * margin) / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2));
    const dir = camera.position.clone().sub(controls.target).normalize();
    if (config.environment === 'bay' && dir.y < 0.15) dir.y = 0.15;
    moveCamera({ position: center.clone().addScaledVector(dir.normalize(), dist), target: center });
  }

  // Starting view: the configured one, or the whole model.
  const visibleModel = () => meshes.filter(m => m.visible && !startsWithAny(nameOf.get(m)!, config.insideHide));
  const homeView = (): View => {
    if (config.view) {
      // On narrow (portrait) screens, step back so the whole model still fits.
      const t = new THREE.Vector3(...config.view.target);
      const p = new THREE.Vector3(...config.view.position);
      const k = camera.aspect < 1.2 ? Math.min(2.2, 1.2 / camera.aspect) : 1;
      return { position: t.clone().lerp(p, k).toArray() as Vec3, target: config.view.target };
    }
    const b = boxOf(visibleModel());
    const c = b.getCenter(new THREE.Vector3());
    const r = b.getBoundingSphere(new THREE.Sphere()).radius;
    return { position: [c.x + r * 1.6, c.y + r * 0.7, c.z + r * 1.9], target: [c.x, c.y, c.z] };
  };
  controls.minDistance = 1;
  controls.maxDistance = boxOf(meshes).getBoundingSphere(new THREE.Sphere()).radius * 4;

  // --- Labels (hotspots, part names) ---
  type Label = { el: HTMLElement; at: () => THREE.Vector3 | null };
  let labels: Label[] = [];
  const projected = new THREE.Vector3();
  function setLabels(next: Label[]) {
    labels = next;
    labelLayer.replaceChildren(...next.map(l => l.el));
  }
  function updateLabels() {
    const { width, height } = stage.getBoundingClientRect();
    for (const { el, at } of labels) {
      const p = at();
      if (!p) { el.style.display = 'none'; continue; }
      projected.copy(p).project(camera);
      const show = projected.z < 1 && Math.abs(projected.x) < 1.05 && Math.abs(projected.y) < 1.05;
      el.style.display = show ? '' : 'none';
      if (show) el.style.transform = `translate(${(projected.x * 0.5 + 0.5) * width}px, ${(-projected.y * 0.5 + 0.5) * height}px)`;
    }
  }

  // --- Modes ---
  let mode: Mode = 'explore';
  const finishedState = () => {
    timeline?.showFinished();
    for (const o of named) if (startsWithAny(o.name, config.hide)) o.visible = false;
  };
  const restoreMaterials = () => { for (const m of meshes) m.material = original.get(m)!; };

  // Explore
  const hotspotObjects = config.hotspots.map(h => gltf.scene.getObjectByName(h.object) ?? null);
  const hotspotButtons = [...root.querySelectorAll<HTMLButtonElement>('[data-hotspot]')];
  const hotspotNote = $('[data-hotspot-note]');
  function selectHotspot(i: number) {
    hotspotButtons.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j)));
    const obj = hotspotObjects[i];
    if (hotspotNote) {
      hotspotNote.hidden = false;
      hotspotNote.querySelector('h3')!.textContent = config.hotspots[i].label;
      hotspotNote.querySelector('p')!.textContent = config.hotspots[i].text;
    }
    if (obj) frame(boxOf([obj]), 1.8);
  }
  hotspotButtons.forEach((b, i) => b.addEventListener('click', () => selectHotspot(i)));

  function enterExplore() {
    finishedState();
    restoreMaterials();
    setLabels(config.hotspots.flatMap((h, i) => {
      const obj = hotspotObjects[i];
      if (!obj) return [];
      const el = document.createElement('button');
      el.className = 'marker';
      el.textContent = String(i + 1);
      el.setAttribute('aria-label', h.label);
      el.addEventListener('click', () => selectHotspot(i));
      const center = boxOf([obj]).getCenter(new THREE.Vector3());
      return [{ el, at: () => center }];
    }));
  }

  // Inside
  const ghost = ghostMaterial();
  const highlight = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
  const cutCopy = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
  const cutPlane = new THREE.Plane();
  const mapMaterial = (mat: THREE.Material | THREE.Material[], fn: (m: THREE.Material) => THREE.Material) =>
    Array.isArray(mat) ? mat.map(fn) : fn(mat);
  const highlightOf = (m: THREE.Mesh) => {
    if (!highlight.has(m)) highlight.set(m, mapMaterial(original.get(m)!, src => {
      const c = src.clone() as THREE.MeshStandardMaterial;
      if ('emissive' in c) { c.emissive = HIGHLIGHT.clone(); c.emissiveIntensity = 0.45; }
      return c;
    }));
    return highlight.get(m)!;
  };
  const cutOf = (m: THREE.Mesh) => {
    if (!cutCopy.has(m)) cutCopy.set(m, mapMaterial(original.get(m)!, src => {
      const c = src.clone();
      c.clippingPlanes = [cutPlane];
      c.side = THREE.DoubleSide;
      return c;
    }));
    return cutCopy.get(m)!;
  };

  let part = 0;
  let style: 'xray' | 'cutaway' = 'xray';
  const partButtons = [...root.querySelectorAll<HTMLButtonElement>('[data-part]')];
  const opacityInput = $<HTMLInputElement>('[data-opacity]');
  const cutInput = $<HTMLInputElement>('[data-cut]');
  const styleButtons = [...root.querySelectorAll<HTMLButtonElement>('[data-style]')];

  // Cut along the model's thinner horizontal axis unless the exhibit says otherwise.
  let axis: 'x' | 'y' | 'z' = config.cutAxis ?? 'z';
  let cutRange: [number, number] = [0, 1];
  function setupCut() {
    const b = boxOf(meshes.filter(m => partOf.get(m)! >= 0));
    if (b.isEmpty()) return;
    const size = b.getSize(new THREE.Vector3());
    if (!config.cutAxis) axis = size.x < size.z ? 'x' : 'z';
    cutRange = [b.min[axis], b.max[axis]];
  }
  function applyCut() {
    const t = Number(cutInput?.value ?? 50) / 100;
    const normal = new THREE.Vector3();
    normal[axis] = -1;
    // Everything beyond the plane is cut away; the slider moves it from the far side to the near side.
    cutPlane.set(normal, THREE.MathUtils.lerp(cutRange[1], cutRange[0], t));
  }

  function applyInside() {
    for (const m of meshes) {
      const inPart = partOf.get(m) === part;
      m.material = inPart ? highlightOf(m) : style === 'xray' ? ghost : cutOf(m);
      m.renderOrder = inPart ? 0 : 1;
    }
    ghost.uniforms.opacity.value = Number(opacityInput?.value ?? 35) / 100;
    applyCut();
    partButtons.forEach((b, j) => b.setAttribute('aria-pressed', String(j === part)));
    styleButtons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.style === style)));
    root.querySelectorAll<HTMLElement>('[data-style-control]').forEach(el => { el.hidden = el.dataset.styleControl !== style; });
  }

  function selectPart(i: number, fly = true) {
    part = i;
    applyInside();
    const objs = meshes.filter(m => partOf.get(m) === i && m.visible);
    if (fly && objs.length) frame(boxOf(objs), 1.2);
    const p = config.parts[i];
    const el = document.createElement('div');
    el.className = 'tag';
    el.textContent = p.name;
    const objsBox = objs.length ? boxOf(objs) : null;
    const top = objsBox ? new THREE.Vector3(objsBox.getCenter(new THREE.Vector3()).x, objsBox.max.y, objsBox.getCenter(new THREE.Vector3()).z) : null;
    setLabels(top ? [{ el, at: () => top }] : []);
  }
  partButtons.forEach((b, i) => b.addEventListener('click', () => selectPart(i)));
  styleButtons.forEach(b => b.addEventListener('click', () => { style = b.dataset.style as typeof style; applyInside(); }));
  opacityInput?.addEventListener('input', applyInside);
  cutInput?.addEventListener('input', applyCut);

  function enterInside() {
    finishedState();
    for (const o of named) if (startsWithAny(o.name, config.insideHide)) o.visible = false;
    setupCut();
    selectPart(part, false);
  }

  // Mode switching
  const tabs = [...root.querySelectorAll<HTMLButtonElement>('[role="tab"][data-mode]')];
  const panels = [...root.querySelectorAll<HTMLElement>('[data-panel]')];
  function setMode(next: Mode) {
    if (mode === 'timeline' && next !== 'timeline') timeline?.stop();
    mode = next;
    tabs.forEach(t => t.setAttribute('aria-selected', String(t.dataset.mode === next)));
    panels.forEach(p => { p.hidden = p.dataset.panel !== next; });
    if (next === 'explore') enterExplore();
    if (next === 'inside') enterInside();
    if (next === 'timeline' && timeline) {
      restoreMaterials();
      setLabels([]);
      timeline.start(setLabels);
    }
  }
  tabs.forEach(t => t.addEventListener('click', () => setMode(t.dataset.mode as Mode)));

  $('[data-reset]')?.addEventListener('click', () => moveCamera(homeView()));
  $('[data-fullscreen]')?.addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else root.querySelector<HTMLElement>('[data-viewer-shell]')?.requestFullscreen?.();
  });

  // --- Start ---
  enterExplore();
  moveCamera(homeView(), true);
  status.hidden = true;
  root.querySelector('.poster')?.remove();

  // Only draw while the viewer is on screen.
  let onScreen = true;
  new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; }).observe(stage);

  const timer = new THREE.Timer();
  renderer.setAnimationLoop(time => {
    timer.update(time);
    const dt = Math.min(timer.getDelta(), 0.1); // don't jump ahead after a background tab
    if (!onScreen) return;
    if (mode === 'timeline') timeline?.tick(dt);
    if (move) {
      move.t = Math.min(1, move.t + dt / CAMERA_MOVE_SECONDS);
      const e = move.t * move.t * (3 - 2 * move.t);
      camera.position.lerpVectors(move.fromP, move.toP, e);
      controls.target.lerpVectors(move.fromT, move.toT, e);
      if (move.t === 1) move = null;
    }
    controls.update();
    env.update?.(camera);
    updateLabels();
    renderer.render(scene, camera);
  });
}
