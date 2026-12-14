import * as THREE from 'three';

/** An inset close-up drawn in code, shown beside the main model for parts that have one. */
export interface Closeup {
  kind: 'strands';
  strands: number;
  wires: number;
  caption: string;
}

/** Points of a hexagonal bundle, ring by ring: 1, 7, 19, 37, 61, 91… */
function hexPoints(rings: number): [number, number][] {
  const pts: [number, number][] = [[0, 0]];
  const dirs = [0, 1, 2, 3, 4, 5].map(k => [Math.cos((k * Math.PI) / 3), Math.sin((k * Math.PI) / 3)]);
  for (let r = 1; r <= rings; r++) {
    for (let side = 0; side < 6; side++) {
      const [ax, ay] = dirs[side];
      const [bx, by] = dirs[(side + 2) % 6];
      for (let step = 0; step < r; step++) pts.push([ax * r + bx * step, ay * r + by * step]);
    }
  }
  return pts;
}
const ringsFor = (n: number) => {
  let r = 0;
  while (3 * r * (r + 1) + 1 < n) r++;
  return r;
};

/** Draws the cut end of a cable: strands of wires packed in hexagons, the centre strand highlighted. */
function buildStrands(spec: Closeup) {
  const group = new THREE.Group();
  const strandPts = hexPoints(ringsFor(spec.strands)).slice(0, spec.strands);
  const wirePts = hexPoints(3); // 37 wires per strand drawn; the real count is in the caption
  const wireR = 0.025;
  const strandPitch = wireR * 2 * 7.2; // across one strand, with a small gap
  const L = 3;
  const geo = new THREE.CylinderGeometry(wireR, wireR, 1, 10, 1);
  geo.rotateX(Math.PI / 2);
  const steel = new THREE.MeshStandardMaterial({ color: '#c9ccd2', metalness: 0.85, roughness: 0.32 });
  const hot = new THREE.MeshStandardMaterial({ color: '#ff6a33', metalness: 0.4, roughness: 0.4, emissive: '#ff6a33', emissiveIntensity: 0.25 });
  const count = strandPts.length * wirePts.length;
  const wires = new THREE.InstancedMesh(geo, steel, count - wirePts.length);
  const centre = new THREE.InstancedMesh(geo, hot, wirePts.length);
  const m = new THREE.Matrix4();
  let n = 0;
  strandPts.forEach(([sx, sy], si) => {
    // Hex rows are offset; convert axial-ish points to a flat layout.
    const x0 = sx * strandPitch * 0.92;
    const y0 = sy * strandPitch * 0.92;
    const len = L - (si % 5) * 0.12; // staggered cut ends read better
    wirePts.forEach(([wx, wy], wi) => {
      m.compose(
        new THREE.Vector3(x0 + wx * wireR * 2, y0 + wy * wireR * 2, -len / 2),
        new THREE.Quaternion(),
        new THREE.Vector3(1, 1, len),
      );
      if (si === 0) centre.setMatrixAt(wi, m);
      else wires.setMatrixAt(n++, m);
    });
  });
  group.add(wires, centre);
  // The cable's outer wrapping, peeled back from the cut end.
  const R = (ringsFor(spec.strands) + 0.75) * strandPitch * 0.92;
  const jacket = new THREE.Mesh(
    new THREE.CylinderGeometry(R, R, L * 0.7, 48, 1, true, 0, Math.PI * 1.35),
    new THREE.MeshStandardMaterial({ color: '#c0362c', roughness: 0.6, side: THREE.DoubleSide }),
  );
  jacket.rotation.x = Math.PI / 2;
  jacket.position.z = -L * 0.65;
  group.add(jacket);
  const fit = 1 / R;
  group.scale.setScalar(fit);
  return group;
}

export function createCloseup(figure: HTMLElement | null) {
  const stage = figure?.querySelector<HTMLElement>('[data-closeup-stage]');
  const caption = figure?.querySelector<HTMLElement>('[data-closeup-caption]');
  let renderer: THREE.WebGLRenderer | null = null;
  let scene: THREE.Scene | null = null;
  let camera: THREE.PerspectiveCamera | null = null;
  let model: THREE.Object3D | null = null;
  let current: Closeup | undefined;
  let frame = 0;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const timer = new THREE.Timer();

  function ensure() {
    if (renderer || !stage) return;
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    stage.appendChild(renderer.domElement);
    scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight('#ffffff', '#3a3f4a', 1.6));
    const key = new THREE.DirectionalLight('#fff4e0', 2.6);
    key.position.set(3, 4, 5);
    scene.add(key);
    camera = new THREE.PerspectiveCamera(32, 1, 0.1, 50);
    camera.position.set(2.3, 1.4, 3.1);
    camera.lookAt(0, 0, -0.5);
  }
  function resize() {
    if (!renderer || !stage || !camera) return;
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  function loop(t: number) {
    frame = requestAnimationFrame(loop);
    timer.update(t);
    if (model && !reduced.matches) model.rotation.z += timer.getDelta() * 0.25;
    renderer!.render(scene!, camera!);
  }

  function show(spec: Closeup | undefined) {
    if (!figure) return;
    if (spec === current) return;
    current = spec;
    cancelAnimationFrame(frame);
    if (!spec) { figure.hidden = true; return; }
    ensure();
    if (model) { scene!.remove(model); model.traverse(o => { if (o instanceof THREE.Mesh) o.geometry.dispose(); }); }
    model = buildStrands(spec);
    scene!.add(model);
    if (caption) caption.textContent = spec.caption;
    figure.hidden = false;
    resize();
    frame = requestAnimationFrame(loop);
  }
  if (stage) new ResizeObserver(resize).observe(stage);
  return { show };
}
