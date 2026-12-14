import * as THREE from 'three';

/**
 * Golden-hour sky, sun and calm water, matching the Golden Gate .blend world.
 * Models set `environment: bay` in exhibit.md to use it.
 */
export function addBayEnvironment(scene: THREE.Scene, renderer: THREE.WebGLRenderer) {
  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(1300, 32, 64),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      vertexShader: /* glsl */ `
        varying vec3 vDirection;
        void main() {
          vDirection = position;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vDirection;
        void main() {
          float h = normalize(vDirection).y;
          vec3 c = mix(vec3(1.0, 0.262, 0.044), vec3(0.93, 0.451, 0.175), clamp(h / 0.12, 0.0, 1.0));
          c = mix(c, vec3(0.188, 0.305, 0.462), clamp((h - 0.12) / 0.20, 0.0, 1.0));
          c = mix(c, vec3(0.011, 0.033, 0.089), clamp((h - 0.32) / 0.43, 0.0, 1.0));
          gl_FragColor = vec4(c * 1.45, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }),
  );
  const skyScene = new THREE.Scene();
  skyScene.add(sky.clone());
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(skyScene, 0, 1, 2000).texture;
  pmrem.dispose();
  scene.add(sky);

  const sun = new THREE.DirectionalLight(new THREE.Color(1.0, 0.78, 0.52), 5.5);
  sun.position.set(-0.522, 0.339, 0.783);
  // A hemisphere light has no specular, so the blue fill doesn't glint off the water.
  const fill = new THREE.HemisphereLight(new THREE.Color(0.65, 0.8, 1.0), 0x000000, 0.45);
  const water = new THREE.Mesh(
    new THREE.PlaneGeometry(2200, 2200),
    new THREE.MeshStandardMaterial({ color: new THREE.Color(0.002, 0.014, 0.027), roughness: 0.06, metalness: 0.05 }),
  );
  water.rotation.x = -Math.PI / 2;
  scene.add(sun, fill, water);

  return { update: (camera: THREE.Camera) => sky.position.copy(camera.position) };
}
