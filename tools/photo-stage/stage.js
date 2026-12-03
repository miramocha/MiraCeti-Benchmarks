// Photo stage: renders her in a plain room with four pins, from one fixed camera, so a photo set only differs by pose.
// The ground truth (which pin is on her left, right, front, behind, and on each image side) is worked out here from
// the same positions the render uses.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { VRMAnimationLoaderPlugin, VRMLookAtQuaternionProxy, createVRMAnimationClip } from "@pixiv/three-vrm-animation";

const WIDTH = 1280;
const HEIGHT = 720;
const ARM_DOWN_RAD = 1.2; // same as CetiLens's avatar.ts
// Yaw of her body. At 0 she faces +z, toward the camera, and her left is +x (the image's right).
const POSES = {
  camera: 0,
  away: Math.PI,
  "image-left": -Math.PI / 2, // she faces the image's left edge (-x)
  "image-right": Math.PI / 2,
};
// Fixed room spots. Labels read the same mirrored; colors stay clear of the test avatars' red, green and blue
// jackets (so the capsule arm's halves need colors other than yellow).
// Facing the camera: pin 1 on her left, 8 on her right, 0 in front, 11 behind. Front and behind sit off to the side
// so she does not hide them. Across the image: 8, other person 1, 11, her, 0, other person 2, 1.
const PINS = [
  { label: "1", color: "yellow", hex: "#f2c200", x: 1.95, z: -0.2 },
  { label: "8", color: "brown", hex: "#8b5a2b", x: -1.95, z: -0.2 },
  { label: "0", color: "orange", hex: "#f08a1c", x: 0.38, z: 0.9 },
  { label: "11", color: "purple", hex: "#8a3fd0", x: -0.55, z: -1.4 },
];
const SIGN_Y = 1.25;
// Where the other people (serve.py --other, in order) stand, facing the camera: on her right, on her left, then a
// back row behind each of those. The back row stands wide so the front row does not hide it.
const OTHERS = [
  { x: -0.98, z: 0.35 },
  { x: 0.98, z: 0.35 },
  { x: -2.1, z: -1.4 },
  { x: 2.1, z: -1.4 },
];

// Plain shapes on the floor for ?objects=1. Colors stay clear of each other and of the jackets' exact hues. The
// back two stand far behind, in the gaps between her and the people beside her, so they show in every view.
// Across the image: cube, pyramid, sphere, her, torus, cylinder, cone.
const SHAPES = [
  { label: "orange cube", shape: "cube", color: "orange", hex: "#f08a1c", x: -1.3, z: 0.6 },
  { label: "teal pyramid", shape: "pyramid", color: "teal", hex: "#1f9e95", x: -0.48, z: 0.6 },
  { label: "white sphere", shape: "sphere", color: "white", hex: "#f4f4f4", x: -0.62, z: -2.0 },
  { label: "yellow cylinder", shape: "cylinder", color: "yellow", hex: "#f2c200", x: 0.48, z: 0.6 },
  { label: "magenta cone", shape: "cone", color: "magenta", hex: "#d0308c", x: 1.3, z: 0.6 },
  { label: "black torus", shape: "torus", color: "black", hex: "#222222", x: 0.62, z: -2.0 },
];

const params = new URLSearchParams(location.search);
// ?pins=0 leaves the pins out; saved files then end in -nopins. ?objects=1 adds the shapes, without pins, and
// saved files end in -objects. ?bg=0 hides the --background image.
const SHOW_OBJECTS = params.get("objects") === "1";
const SHOW_PINS = params.get("pins") !== "0" && params.get("sheet") !== "1" && !SHOW_OBJECTS;
const SUFFIX = SHOW_OBJECTS ? "-objects" : SHOW_PINS ? "" : "-nopins";
const statusEl = document.getElementById("status");
const truthEl = document.getElementById("truth");
const canvas = document.getElementById("stage");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(WIDTH, HEIGHT, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color("#e8e4de");
const camera = new THREE.PerspectiveCamera(40, WIDTH / HEIGHT, 0.1, 50);
camera.position.set(0, 1.2, 3.6);
camera.lookAt(0, 0.85, 0);

scene.add(new THREE.HemisphereLight("#ffffff", "#9a968f", 2.2));
const sun = new THREE.DirectionalLight("#ffffff", 1.4);
sun.position.set(1, 4, 3);
scene.add(sun);

const floor = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.MeshLambertMaterial({ color: "#c8c6c2" }));
floor.rotation.x = -Math.PI / 2;
scene.add(floor);
const wall = new THREE.Mesh(new THREE.PlaneGeometry(20, 6), new THREE.MeshLambertMaterial({ color: "#e8e4de" }));
wall.position.set(0, 3, -4);
scene.add(wall);

if (SHOW_PINS) for (const pin of PINS) scene.add(makePin(pin));
if (SHOW_OBJECTS) for (const item of SHAPES) scene.add(makeShape(item));

function makeShape(item) {
  const material = new THREE.MeshLambertMaterial({ color: item.hex });
  const geometry = {
    cube: () => new THREE.BoxGeometry(0.4, 0.4, 0.4),
    pyramid: () => new THREE.ConeGeometry(0.3, 0.45, 4),
    sphere: () => new THREE.SphereGeometry(0.22, 32, 16),
    cylinder: () => new THREE.CylinderGeometry(0.17, 0.17, 0.45, 32),
    cone: () => new THREE.ConeGeometry(0.22, 0.5, 32),
    torus: () => new THREE.TorusGeometry(0.2, 0.08, 16, 48),
  }[item.shape]();
  const mesh = new THREE.Mesh(geometry, material);
  geometry.computeBoundingBox();
  mesh.position.set(item.x, -geometry.boundingBox.min.y, item.z);
  if (item.shape === "pyramid") mesh.rotation.y = Math.PI / 4;
  return mesh;
}

// The --background image on a plane at the wall, sized to fill the camera's view there.
async function addBackground() {
  const texture = await new THREE.TextureLoader().loadAsync("background");
  texture.colorSpace = THREE.SRGBColorSpace;
  const distance = camera.position.z - wall.position.z;
  const height = 2 * distance * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.1;
  const aspect = texture.image.width / texture.image.height;
  const width = Math.max(height * aspect, height * camera.aspect);
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(width, width / aspect), new THREE.MeshBasicMaterial({ map: texture }));
  plane.position.set(0, camera.position.y, wall.position.z + 0.01);
  plane.name = "background";
  scene.add(plane);
}

function makePin(pin) {
  const group = new THREE.Group();
  group.position.set(pin.x, 0, pin.z);
  const material = new THREE.MeshLambertMaterial({ color: pin.hex });
  // The post stops under the sign so it does not cover the label.
  const postTop = SIGN_Y - 0.16;
  const post = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, postTop, 12), material);
  post.position.y = postTop / 2;
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.03, 24), material);
  base.position.y = 0.015;
  const sign = new THREE.Sprite(new THREE.SpriteMaterial({ map: signTexture(pin) }));
  sign.position.y = SIGN_Y;
  sign.scale.set(0.34, 0.34, 1);
  group.add(post, base, sign);
  return group;
}

function signTexture(pin) {
  const size = 256;
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const g = c.getContext("2d");
  g.fillStyle = pin.hex;
  g.beginPath();
  g.arc(size / 2, size / 2, size / 2 - 4, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = "#ffffff";
  g.font = `bold ${pin.label.length > 1 ? 120 : 150}px Arial, sans-serif`;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(pin.label, size / 2, size / 2 + 8);
  const texture = new THREE.CanvasTexture(c);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

// Loads a VRM. With a pose name (a .vrma in serve.py --poses) it holds that pose; without one, arms down.
async function loadVrm(url, pose) {
  const loader = new GLTFLoader();
  loader.register((parser) => new VRMLoaderPlugin(parser));
  const gltf = await loader.loadAsync(url);
  const vrm = gltf.userData.vrm;
  VRMUtils.removeUnnecessaryVertices(gltf.scene);
  VRMUtils.rotateVRM0(vrm); // sets vrm.scene's own yaw, so the pose turns a wrapper group instead
  vrm.scene.traverse((node) => (node.frustumCulled = false));
  if (pose) {
    await applyPose(vrm, pose);
    return vrm;
  }
  // A VRM 0.x rig faces -z inside its rotated scene, so its arms come down the other way round.
  const down = vrm.meta.metaVersion === "0" ? -ARM_DOWN_RAD : ARM_DOWN_RAD;
  vrm.humanoid.getNormalizedBoneNode("leftUpperArm").rotation.z = -down;
  vrm.humanoid.getNormalizedBoneNode("rightUpperArm").rotation.z = down;
  return vrm;
}

// Plays a VRMA's first frame on the VRM and keeps its mixer, so settle() can hold the pose. The hips keep only their
// height from the clip, so each person stays on their spot.
const mixers = new WeakMap(); // VRM -> its pose's AnimationMixer

async function applyPose(vrm, pose) {
  const loader = new GLTFLoader();
  loader.register((parser) => new VRMAnimationLoaderPlugin(parser));
  const gltf = await loader.loadAsync(`poses/${pose}.vrma`);
  const animation = gltf.userData.vrmAnimations?.[0];
  if (!animation) throw new Error(`${pose}.vrma has no VRM animation`);
  if (vrm.lookAt) {
    // Clips bind eye look to this node. Made here so createVRMAnimationClip does not make one and warn.
    const proxy = new VRMLookAtQuaternionProxy(vrm.lookAt);
    proxy.name = "VRMLookAtQuaternionProxy";
    vrm.scene.add(proxy);
  }
  const clip = createVRMAnimationClip(animation, vrm);
  const hips = vrm.humanoid.getNormalizedBoneNode("hips");
  const track = clip.tracks.find((item) => item.name === `${hips?.name ?? ""}.position`);
  if (track) {
    for (let i = 0; i < track.values.length; i += 3) {
      track.values[i] = 0;
      track.values[i + 2] = 0;
    }
  }
  const mixer = new THREE.AnimationMixer(vrm.scene);
  mixer.clipAction(clip).play();
  mixer.update(0);
  mixers.set(vrm, mixer);
}

// The image half a spot falls in, and its x in pixels.
function onImage(x, y, z) {
  const ndc = new THREE.Vector3(x, y, z).project(camera);
  return { image_side: ndc.x < 0 ? "left" : "right", image_x: Math.round(((ndc.x + 1) / 2) * WIDTH) };
}

function sideOfHer(x, z, forward, left) {
  const spot = new THREE.Vector3(x, 0, z);
  const ahead = spot.dot(forward);
  const leftward = spot.dot(left);
  return Math.abs(leftward) >= Math.abs(ahead) ? (leftward > 0 ? "left" : "right") : ahead > 0 ? "front" : "behind";
}

// Where each pin (and each other person shown) is, seen from her and from the camera.
function groundTruth(pose, yaw, others) {
  const forward = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const left = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
  const pins = (SHOW_PINS ? PINS : []).map((pin) => {
    return {
      pin: pin.label,
      color: pin.color,
      her_side: sideOfHer(pin.x, pin.z, forward, left),
      ...onImage(pin.x, SIGN_Y, pin.z),
      distance_m: Math.round(Math.hypot(pin.x, pin.z) * 10) / 10,
    };
  });
  const bySide = Object.fromEntries(["left", "right", "front", "behind"].map((s) => [s, pins.find((p) => p.her_side === s)?.pin ?? null]));
  const truth = { pose, yaw_deg: Math.round((yaw * 180) / Math.PI), her: bySide, pins, width: WIDTH, height: HEIGHT };
  truth.her_image_x = onImage(0, 1, 0).image_x;
  truth.objects = objectsTruth(forward, left);
  truth.others = others.map(({ name, spot }) => ({
    name,
    her_side: sideOfHer(spot.x, spot.z, forward, left),
    ...onImage(spot.x, 1, spot.z),
  }));
  return truth;
}

// Each shape: the side of her it is on, its place in the image, and whether it stands in front of her or behind.
function objectsTruth(forward, left) {
  if (!SHOW_OBJECTS) return [];
  return SHAPES.map((item) => ({
    label: item.label,
    shape: item.shape,
    color: item.color,
    her_side: forward ? sideOfHer(item.x, item.z, forward, left) : null,
    depth: item.z > 0 ? "in front of her line" : "behind her line",
    ...onImage(item.x, 0.2, item.z),
  })).sort((a, b) => a.image_x - b.image_x);
}

function settle(vrms) {
  for (const vrm of vrms) {
    mixers.get(vrm)?.update(0);
    vrm.springBoneManager?.reset();
    for (let i = 0; i < 90; i++) vrm.update(1 / 60);
  }
}

async function save(name, truth) {
  const png = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  await fetch(`save/${name}.png`, { method: "POST", body: png });
  if (truth) await fetch(`save/${name}.json`, { method: "POST", body: JSON.stringify(truth, null, 2) });
}

function show(name, truth) {
  renderer.render(scene, camera);
  truthEl.textContent = truth ? JSON.stringify(truth, null, 2) : "(no her)";
  statusEl.textContent = `showing ${name}`;
}

async function main() {
  // serve.py's names and poses; ?herpose= overrides her pose for this page.
  const config = await (await fetch("config.json")).json();
  if (config.background && params.get("bg") !== "0" && params.get("sheet") !== "1") await addBackground();
  const herPose = params.get("herpose") ?? config.her_pose;
  const vrm = await loadVrm("avatar.vrm", herPose);
  const body = new THREE.Group();
  body.add(vrm.scene);
  scene.add(body);
  // Other people are optional (serve.py --other); views that need more of them than were given are skipped.
  const names = config.others.slice(0, OTHERS.length);
  const others = await Promise.all(
    names.map(async (name, i) => {
      const other = await loadVrm(`other-${i}.vrm`, config.other_poses[i]);
      other.scene.position.set(OTHERS[i].x, 0, OTHERS[i].z);
      scene.add(other.scene);
      return { name, vrm: other, spot: OTHERS[i] };
    }),
  );

  const views = [
    ...Object.entries(POSES).map(([pose, yaw]) => ({ name: `face-${pose}`, pose, yaw, her: true, others: 0 })),
    { name: "no-her", pose: null, yaw: 0, her: false, others: 0 },
    { name: "two-people", pose: "camera", yaw: 0, her: true, others: 1 },
    { name: "three-people", pose: "camera", yaw: 0, her: true, others: 2 },
    { name: "three-people-away", pose: "away", yaw: POSES.away, her: true, others: 2 },
    { name: "crowd", pose: "camera", yaw: 0, her: true, others: Math.max(others.length, 3) },
    { name: "others-only", pose: null, yaw: 0, her: false, others: others.length },
  ].filter((view) => view.others <= others.length && (view.her || view.name === "no-her" || view.others > 0));
  const stage = (view) => {
    body.visible = view.her;
    body.rotation.y = view.yaw;
    const shown = others.slice(0, view.others);
    others.forEach((other, i) => (other.vrm.scene.visible = i < view.others));
    settle([vrm, ...shown.map((other) => other.vrm)]);
    let truth = view.her ? groundTruth(view.pose, view.yaw, shown) : null;
    if (!view.her && (shown.length || SHOW_OBJECTS)) {
      truth = {
        pose: null,
        her: null,
        others: shown.map(({ name, spot }) => ({ name, ...onImage(spot.x, 1, spot.z) })),
        objects: objectsTruth(null, null),
      };
    }
    show(view.name, truth);
    return truth;
  };

  // ?sheet=1 saves reference views for a character sheet: her alone on white, closer in, at turns the photo poses
  // don't use, so a sheet never repeats a test photo's pixels.
  if (params.get("sheet") === "1") {
    floor.visible = wall.visible = false;
    scene.background = new THREE.Color("#ffffff");
    camera.position.set(0, 1.0, 2.7);
    camera.lookAt(0, 0.8, 0);
    const turns = { front: 25, back: 205, "side-a": 115, "side-b": -65 };
    for (const [name, deg] of Object.entries(turns)) {
      await save(`sheet-${name}`, stage({ name: `sheet-${name}`, pose: null, yaw: (deg * Math.PI) / 180, her: true, others: 0 }));
    }
    statusEl.textContent = `saved sheet ${Object.keys(turns).join(", ")}`;
    document.title = "Photo stage: saved";
    return;
  }
  if (params.get("auto") === "1") {
    for (const view of views) await save(view.name + SUFFIX, stage(view));
    statusEl.textContent = `saved ${views.map((v) => v.name).join(", ")}`;
    document.title = "Photo stage: saved";
    return;
  }
  const name = params.get("view") ?? `face-${params.get("pose") in POSES ? params.get("pose") : "camera"}`;
  const view = views.find((v) => v.name === name) ?? views[0];
  const truth = stage(view);
  document.getElementById("save").onclick = async () => {
    await save(view.name + SUFFIX, truth);
    statusEl.textContent = `saved ${view.name}`;
  };
}

main().catch((error) => {
  statusEl.textContent = `error: ${error.message}`;
  console.error(error);
});
