// Moving parts in Explore and Inside: buttons that play a piece of the model's own animation,
// such as opening the shuttle's payload bay doors. Each part names the objects it moves and two
// frames of the Blender animation: its resting pose (as in the finished model) and its other pose.
// Playing between the two frames replays the motion as animated, so linked parts (gear and gear
// doors) move in the right order.
import * as THREE from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';

export interface MovingPart {
  name: string;
  states: [string, string]; // button labels for the resting and the other pose, e.g. Closed, Open
  objects: string[]; // object-name prefixes this part moves
  frames: [number, number]; // Blender frames of the resting and the other pose
  needs?: string; // another part that must be in its other pose first (the arm needs the doors open)
}

const FPS = 30;
const SPEED = 0.5; // half speed, like the timeline, so the motion is easy to follow

export function createMovingParts(o: { root: HTMLElement; gltf: GLTF; parts: MovingPart[] }) {
  const { gltf } = o;
  const startsWithAny = (name: string, prefixes: string[]) => prefixes.some(p => name.startsWith(p));
  const parts = o.parts.map(part => {
    // The tracks of every clip that move this part's objects, gathered into one clip.
    const tracks = gltf.animations.flatMap(c => c.tracks).filter(t => {
      const node = THREE.PropertyBinding.parseTrackName(t.name).nodeName;
      return startsWithAny(node, part.objects);
    });
    const mixer = new THREE.AnimationMixer(gltf.scene);
    const action = mixer.clipAction(new THREE.AnimationClip(part.name, -1, tracks));
    action.play();
    return { ...part, mixer, frame: part.frames[0], target: part.frames[0], buttons: [] as HTMLButtonElement[] };
  });
  const byName = new Map(parts.map(p => [p.name, p]));

  const apply = (p: (typeof parts)[number]) => p.mixer.setTime(p.frame / FPS);
  const moved = (p: (typeof parts)[number]) => p.target === p.frames[1];

  function set(p: (typeof parts)[number], other: boolean) {
    p.target = p.frames[other ? 1 : 0];
    p.buttons.forEach((b, i) => b.setAttribute('aria-pressed', String((i === 1) === other)));
    // Keep dependent parts consistent: open what this part needs, put back what needs this part.
    if (other && p.needs) { const n = byName.get(p.needs); if (n && !moved(n)) set(n, true); }
    if (!other) for (const q of parts) if (q.needs === p.name && moved(q)) set(q, false);
  }

  const container = o.root.querySelector<HTMLElement>('[data-moving]');
  container?.querySelectorAll<HTMLElement>('[data-moving-part]').forEach((row, i) => {
    const p = parts[i];
    if (!p) return;
    p.buttons = [...row.querySelectorAll<HTMLButtonElement>('button')];
    p.buttons.forEach((b, j) => b.addEventListener('click', () => set(p, j === 1)));
  });

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  return {
    /** Put every part back in its current pose (after the timeline has moved things). */
    applyAll() { for (const p of parts) { p.frame = p.target; apply(p); } },
    /** Back to the resting poses, e.g. for the starting view. */
    reset() { for (const p of parts) set(p, false); this.applyAll(); },
    /** Advance any part that is still moving. Returns true while something moved. */
    tick(dt: number) {
      let any = false;
      for (const p of parts) {
        if (p.frame === p.target) continue;
        // A part that waits for another (the arm for the doors) starts once that one is done.
        const need = p.needs ? byName.get(p.needs) : undefined;
        if (need && moved(p) && need.frame !== need.target) continue;
        // and a part that others need waits for them to finish going back
        if (!moved(p) && parts.some(q => q.needs === p.name && q.frame !== q.target)) continue;
        const step = reduced.matches ? Infinity : dt * FPS * SPEED;
        const dir = Math.sign(p.target - p.frame);
        p.frame = Math.abs(p.target - p.frame) <= step ? p.target : p.frame + dir * step;
        apply(p);
        any = true;
      }
      if (any) gltf.scene.updateMatrixWorld(true);
      return any;
    },
  };
}
