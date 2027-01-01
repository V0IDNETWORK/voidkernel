import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const LIME = 0xd8ff42;

function CoreFallback({ structure, label }) {
  return (
    <svg viewBox="0 0 600 570" role="img" aria-label={label} style={{ width: '100%', height: '100%' }}>
      <defs>
        <linearGradient id="void-metal" x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="#a0b19b" /><stop offset=".2" stopColor="#26332c" /><stop offset=".45" stopColor="#0a100c" /><stop offset=".7" stopColor="#586749" /><stop offset="1" stopColor="#d8ff42" />
        </linearGradient>
        <radialGradient id="void-aura"><stop stopColor="#d8ff42" stopOpacity=".17" /><stop offset="1" stopColor="#d8ff42" stopOpacity="0" /></radialGradient>
      </defs>
      <circle cx="300" cy="290" r="240" fill="url(#void-aura)" />
      <g transform="translate(300 280) rotate(-27)" fill="none">
        <ellipse rx="235" ry="100" stroke="#a9c38a" strokeOpacity=".24" />
        <ellipse rx="155" ry="182" stroke={structure ? '#b6a1ff' : 'url(#void-metal)'} strokeWidth={structure ? '2' : '76'} />
        <ellipse rx="126" ry="158" stroke="#d8ff42" strokeWidth="3" />
        <ellipse rx="177" ry="204" stroke="#d8ff42" strokeOpacity=".45" strokeWidth="1" />
        {Array.from({ length: 28 }, (_, index) => <path key={index} d="M 136 0 L 193 0" stroke="#d8ff42" strokeOpacity={index % 4 === 0 ? '.8' : '.18'} strokeWidth="2" transform={`rotate(${index * 360 / 28})`} />)}
      </g>
    </svg>
  );
}

/** A completely procedural sculpture. No model, HDRI or texture downloads. */
export default function CoreScene({ paused = false, reducedMotion = false, structure = false, lang = 'en', onReady }) {
  const rootRef = useRef(null);
  const canvasRef = useRef(null);
  const controllerRef = useRef(null);
  const modeRef = useRef({ paused, reducedMotion, structure });
  const readyRef = useRef(onReady);
  const [fallback, setFallback] = useState(false);

  useEffect(() => {
    modeRef.current = { paused, reducedMotion, structure };
    controllerRef.current?.update();
  }, [paused, reducedMotion, structure]);

  useEffect(() => { readyRef.current = onReady; }, [onReady]);

  useEffect(() => {
    const root = rootRef.current;
    const canvas = canvasRef.current;
    if (!root || !canvas) return undefined;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' });
    } catch {
      setFallback(true);
      readyRef.current?.();
      return undefined;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.setClearColor(0x000000, 0);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 50);
    camera.position.set(0, 0.12, 9.2);
    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment();
    const environment = pmrem.fromScene(room, 0.035);
    scene.environment = environment.texture;
    scene.environmentIntensity = 0.85;
    room.dispose();
    pmrem.dispose();

    const ambient = new THREE.AmbientLight(0xc8e3b1, 0.5);
    scene.add(ambient);
    const key = new THREE.DirectionalLight(0xffffff, 3);
    key.position.set(-3, 5, 4);
    scene.add(key);
    const rim = new THREE.DirectionalLight(LIME, 4);
    rim.position.set(3, -1, -2);
    scene.add(rim);
    const fill = new THREE.DirectionalLight(0xa1b3a3, 1.3);
    fill.position.set(1, 0, 5);
    scene.add(fill);
    const centerLight = new THREE.PointLight(LIME, 8, 7, 2);
    centerLight.position.set(0, 0, 0.4);
    scene.add(centerLight);

    const sculpture = new THREE.Group();
    sculpture.rotation.set(0.28, -0.46, -0.4);
    scene.add(sculpture);
    const metal = new THREE.MeshPhysicalMaterial({ color: 0x253226, metalness: 0.94, roughness: 0.26, clearcoat: 0.95, clearcoatRoughness: 0.18, flatShading: true });
    const brightMetal = new THREE.MeshPhysicalMaterial({ color: 0x52634a, metalness: 0.96, roughness: 0.24, clearcoat: 0.7, flatShading: true });
    const innerMetal = new THREE.MeshStandardMaterial({ color: 0x526e39, metalness: 0.85, roughness: 0.4, emissive: LIME, emissiveIntensity: 0.045 });
    const glow = new THREE.MeshBasicMaterial({ color: LIME, toneMapped: false });
    const fineGlow = new THREE.LineBasicMaterial({ color: LIME, transparent: true, opacity: 0.72 });

    // A hollow, helically twisted hexagonal torus gives the object its machined facets.
    const steps = 180;
    const sides = 6;
    const vertices = [];
    const indices = [];
    const vertexAt = (t, side, tube = 0.47) => {
      const angle = t * Math.PI * 2;
      const cross = side / sides * Math.PI * 2 + angle * 2;
      const ringRadius = 1.48 + Math.sin(angle * 3) * 0.055;
      const radial = ringRadius + Math.cos(cross) * tube;
      return new THREE.Vector3(Math.cos(angle) * radial, Math.sin(angle) * radial, Math.sin(cross) * tube * 1.12);
    };
    for (let segment = 0; segment <= steps; segment += 1) {
      for (let side = 0; side <= sides; side += 1) {
        const point = vertexAt(segment / steps, side);
        vertices.push(point.x, point.y, point.z);
      }
    }
    for (let segment = 0; segment < steps; segment += 1) {
      for (let side = 0; side < sides; side += 1) {
        const a = segment * (sides + 1) + side;
        const b = a + sides + 1;
        indices.push(a, b, a + 1, b, b + 1, a + 1);
      }
    }
    const toroidGeometry = new THREE.BufferGeometry();
    toroidGeometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    toroidGeometry.setIndex(indices);
    toroidGeometry.computeVertexNormals();
    const toroid = new THREE.Mesh(toroidGeometry, metal);
    sculpture.add(toroid);
    const structureMaterial = new THREE.MeshBasicMaterial({ color: 0xb6a1ff, wireframe: true, transparent: true, opacity: 0.55 });
    const vanes = new THREE.Group();
    sculpture.add(vanes);

    // Six continuous illuminated seams follow the twist instead of a generic wireframe.
    for (let side = 0; side < sides; side += 1) {
      const points = [];
      for (let segment = 0; segment <= steps; segment += 1) points.push(vertexAt(segment / steps, side, 0.475));
      sculpture.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), fineGlow));
    }

    // Individually cut metal vanes: discontinuities reveal an illuminated inner chassis.
    const chassis = new THREE.Mesh(new THREE.TorusGeometry(1.48, 0.389, 6, 150), innerMetal);
    sculpture.add(chassis);
    for (let index = 0; index < 36; index += 1) {
      const t = index / 36;
      const angle = t * Math.PI * 2;
      const point = vertexAt(t, 0, 0);
      const blade = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.98, 0.1), index % 4 === 0 ? brightMetal : metal);
      blade.position.copy(point);
      blade.rotation.set(0, 0, angle - Math.PI / 2);
      blade.rotateY(angle * 2);
      vanes.add(blade);
      if (index % 3 === 0) {
        const seam = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.88, 0.012), glow);
        seam.position.copy(blade.position);
        seam.quaternion.copy(blade.quaternion);
        seam.translateZ(0.057);
        vanes.add(seam);
      }
    }

    const innerRim = new THREE.Mesh(new THREE.TorusGeometry(1.038, 0.012, 8, 150), glow);
    innerRim.position.z = -0.09;
    sculpture.add(innerRim);
    const outerRim = new THREE.Mesh(new THREE.TorusGeometry(2.035, 0.006, 5, 160), new THREE.MeshBasicMaterial({ color: LIME, transparent: true, opacity: 0.4 }));
    outerRim.rotation.x = 0.06;
    sculpture.add(outerRim);

    const orbitGroup = new THREE.Group();
    scene.add(orbitGroup);
    const orbitMaterial = new THREE.LineBasicMaterial({ color: 0x9db38a, transparent: true, opacity: 0.23 });
    [
      { radius: 2.7, x: 1.08, y: 0.2, z: -0.28 },
      { radius: 2.5, x: 0.98, y: -0.65, z: 0.46 },
    ].forEach(({ radius, x, y, z }) => {
      const points = Array.from({ length: 180 }, (_, index) => {
        const angle = index / 179 * Math.PI * 2;
        return new THREE.Vector3(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
      });
      const orbit = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), orbitMaterial);
      orbit.rotation.set(x, y, z);
      orbitGroup.add(orbit);
    });
    const satellite = new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 0), glow);
    satellite.position.set(-2.5, -0.45, 0.2);
    orbitGroup.add(satellite);
    const satellite2 = new THREE.Mesh(new THREE.IcosahedronGeometry(0.028, 0), glow);
    satellite2.position.set(2.1, 0.93, -0.2);
    orbitGroup.add(satellite2);

    const starVertices = [];
    // Deterministic positions keep first render and screenshots consistent.
    for (let index = 0; index < 64; index += 1) {
      const angle = index * 2.39996323;
      const radius = 2.5 + ((index * 37) % 100) / 45;
      starVertices.push(Math.cos(angle) * radius, Math.sin(angle) * radius, -1 - (index % 4));
    }
    const starsGeometry = new THREE.BufferGeometry();
    starsGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starVertices, 3));
    scene.add(new THREE.Points(starsGeometry, new THREE.PointsMaterial({ color: 0xc8d6bd, size: 0.014, transparent: true, opacity: 0.55, sizeAttenuation: true })));

    let frame = 0;
    let lastTime = 0;
    let running = false;
    let visible = true;
    let destroyed = false;
    let rotation = 0;
    let dragging = false;
    let previousX = 0;
    const target = { x: 0, y: 0 };
    const current = { x: 0, y: 0 };
    const canAnimate = () => !destroyed && visible && !document.hidden && !modeRef.current.paused && !modeRef.current.reducedMotion;
    const render = () => {
      toroid.material = modeRef.current.structure ? structureMaterial : metal;
      chassis.visible = !modeRef.current.structure;
      vanes.visible = !modeRef.current.structure;
      sculpture.rotation.x = 0.28 + current.y * 0.12;
      sculpture.rotation.y = -0.46 + current.x * 0.22;
      sculpture.rotation.z = -0.4 + rotation;
      orbitGroup.rotation.z = rotation * -0.2;
      renderer.render(scene, camera);
    };
    const animate = (timestamp) => {
      if (!canAnimate()) { running = false; frame = 0; return; }
      frame = window.requestAnimationFrame(animate);
      if (timestamp - lastTime < 32) return;
      const elapsed = Math.min((timestamp - lastTime) / 1000 || 0, 0.05);
      lastTime = timestamp;
      rotation += elapsed * 0.055;
      current.x += (target.x - current.x) * 0.055;
      current.y += (target.y - current.y) * 0.055;
      render();
    };
    const update = () => {
      if (!destroyed && visible && !document.hidden) render();
      if (canAnimate() && !running) {
        running = true;
        lastTime = performance.now();
        frame = window.requestAnimationFrame(animate);
      } else if (!canAnimate()) {
        window.cancelAnimationFrame(frame);
        frame = 0;
        running = false;
      }
    };
    controllerRef.current = { update };
    const resize = () => {
      const { width, height } = root.getBoundingClientRect();
      if (!width || !height || destroyed) return;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.position.z = camera.aspect < 0.85 ? 10.6 : 9.2;
      camera.updateProjectionMatrix();
      render();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(root);
    const intersection = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update(); }, { rootMargin: '80px' });
    intersection.observe(root);
    const pointerMove = (event) => {
      if (modeRef.current.reducedMotion || modeRef.current.paused) return;
      const bounds = root.getBoundingClientRect();
      target.x = ((event.clientX - bounds.left) / bounds.width - 0.5) * 2;
      target.y = ((event.clientY - bounds.top) / bounds.height - 0.5) * 2;
      if (dragging) rotation += (event.clientX - previousX) * 0.006;
      previousX = event.clientX;
    };
    const pointerDown = (event) => {
      if (!event.isPrimary || (event.pointerType === 'mouse' && event.button !== 0) || modeRef.current.reducedMotion || modeRef.current.paused) return;
      dragging = true;
      previousX = event.clientX;
      canvas.setPointerCapture(event.pointerId);
      canvas.style.cursor = 'grabbing';
    };
    const pointerUp = () => { dragging = false; canvas.style.cursor = 'grab'; };
    const pointerLeave = () => { target.x = 0; target.y = 0; pointerUp(); };
    const keyDown = (event) => {
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      if (event.key === 'ArrowLeft') rotation -= 0.12;
      if (event.key === 'ArrowRight') rotation += 0.12;
      if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
        target.y = THREE.MathUtils.clamp(target.y + (event.key === 'ArrowUp' ? -0.5 : 0.5), -3, 3);
        current.y = target.y;
      }
      // Explicit keyboard changes are discrete, including with motion paused or reduced.
      render();
    };
    const contextLost = (event) => {
      event.preventDefault();
      visible = false;
      update();
      setFallback(true);
    };
    canvas.style.cursor = 'grab';
    canvas.addEventListener('pointermove', pointerMove);
    canvas.addEventListener('pointerdown', pointerDown);
    canvas.addEventListener('pointerup', pointerUp);
    canvas.addEventListener('pointercancel', pointerUp);
    canvas.addEventListener('pointerleave', pointerLeave);
    canvas.addEventListener('keydown', keyDown);
    canvas.addEventListener('webglcontextlost', contextLost);
    document.addEventListener('visibilitychange', update);
    resize();
    update();
    readyRef.current?.();

    return () => {
      destroyed = true;
      controllerRef.current = null;
      window.cancelAnimationFrame(frame);
      observer.disconnect();
      intersection.disconnect();
      document.removeEventListener('visibilitychange', update);
      canvas.removeEventListener('pointermove', pointerMove);
      canvas.removeEventListener('pointerdown', pointerDown);
      canvas.removeEventListener('pointerup', pointerUp);
      canvas.removeEventListener('pointercancel', pointerUp);
      canvas.removeEventListener('pointerleave', pointerLeave);
      canvas.removeEventListener('keydown', keyDown);
      canvas.removeEventListener('webglcontextlost', contextLost);
      const materials = new Set();
      const geometries = new Set();
      scene.traverse((object) => {
        if (object.geometry) geometries.add(object.geometry);
        if (Array.isArray(object.material)) object.material.forEach((material) => materials.add(material));
        else if (object.material) materials.add(object.material);
      });
      geometries.forEach((geometry) => geometry.dispose());
      // The alternate material may be detached when the scene is disposed.
      materials.add(structureMaterial);
      materials.forEach((material) => material.dispose());
      environment.dispose();
      renderer.dispose();
    };
  }, []);

  return (
    <div className="core-scene" ref={rootRef} style={{ width: '100%', height: '100%', position: 'relative' }}>
      <canvas ref={canvasRef} tabIndex={fallback ? -1 : 0} aria-label={lang === 'fa' ? 'هستهٔ سه‌بعدی تعاملی VOIDKERNEL؛ برای چرخش بکشید یا از کلیدهای جهت‌نما استفاده کنید.' : 'Interactive 3D VOIDKERNEL core. Drag or use the arrow keys to rotate.'} role="img" style={{ display: fallback ? 'none' : 'block', width: '100%', height: '100%', touchAction: 'pan-y' }} />
      {fallback && <CoreFallback structure={structure} label={lang === 'fa' ? 'نمای ثابت هستهٔ VOIDKERNEL' : 'Still view of the VOIDKERNEL core'} />}
    </div>
  );
}
