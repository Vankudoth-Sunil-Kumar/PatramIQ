"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

export function HeroScene3D() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [fallbackMode, setFallbackMode] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (mq.matches) {
      setFallbackMode(true);
      return;
    }

    const container = containerRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setFallbackMode(true);
      return;
    }

    const width = container.clientWidth || 560;
    const height = container.clientHeight || 400;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.setSize(width, height);
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    camera.position.set(0, 0.2, 5.6);

    scene.add(new THREE.AmbientLight(0xffffff, 0.7));
    const keyLight = new THREE.DirectionalLight(0x93b4ff, 1.4);
    keyLight.position.set(4, 5, 4);
    scene.add(keyLight);
    const rimLight = new THREE.PointLight(0x22c7b8, 1.1);
    rimLight.position.set(-3, -2, 3);
    scene.add(rimLight);

    const group = new THREE.Group();
    scene.add(group);

    // Floating document sheets
    const sheetGeo = new THREE.BoxGeometry(1.35, 1.8, 0.04);
    const sheetSpecs: Array<{
      pos: [number, number, number];
      rot: [number, number, number];
      color: number;
    }> = [
      { pos: [-2.05, 0.55, -0.4], rot: [0.1, 0.4, -0.08], color: 0x1e293b },
      { pos: [2.05, -0.2, -0.3], rot: [-0.1, -0.4, 0.06], color: 0x172554 },
      { pos: [-1.35, -1.0, 0.3], rot: [0.15, 0.25, 0.05], color: 0x134e4a },
      { pos: [1.45, 0.95, 0.2], rot: [-0.12, -0.2, -0.05], color: 0x1e3a8a },
    ];

    const sheets: Array<{ mesh: THREE.Mesh; baseY: number; phase: number }> = [];
    sheetSpecs.forEach((spec, idx) => {
      const mat = new THREE.MeshStandardMaterial({
        color: spec.color,
        roughness: 0.28,
        metalness: 0.35,
        transparent: true,
        opacity: 0.92,
      });
      const mesh = new THREE.Mesh(sheetGeo, mat);
      mesh.position.set(...spec.pos);
      mesh.rotation.set(...spec.rot);
      group.add(mesh);
      sheets.push({ mesh, baseY: spec.pos[1], phase: idx * 1.4 });

      // Glowing connection line to central core
      const lineGeo = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(...spec.pos),
        new THREE.Vector3(0, 0.1, 0.4),
      ]);
      const lineMat = new THREE.LineBasicMaterial({
        color: 0x22c7b8,
        transparent: true,
        opacity: 0.5,
      });
      group.add(new THREE.Line(lineGeo, lineMat));
    });

    // Central intelligence core
    const coreGeo = new THREE.OctahedronGeometry(0.64, 0);
    const coreMat = new THREE.MeshStandardMaterial({
      color: 0x5b8cff,
      emissive: 0x22c7b8,
      emissiveIntensity: 0.55,
      wireframe: true,
    });
    const core = new THREE.Mesh(coreGeo, coreMat);
    core.position.set(0, 0.1, 0.4);
    group.add(core);

    // Subtle orbital particles
    const particleCount = 60;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 7;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 5;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 4;
    }
    const particleGeo = new THREE.BufferGeometry();
    particleGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const particleMat = new THREE.PointsMaterial({
      color: 0x5b8cff,
      size: 0.045,
      transparent: true,
      opacity: 0.75,
    });
    const particles = new THREE.Points(particleGeo, particleMat);
    group.add(particles);

    const onResize = () => {
      if (!container) return;
      const w = container.clientWidth || 560;
      const h = container.clientHeight || 400;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    const resizeObs = new ResizeObserver(onResize);
    resizeObs.observe(container);

    let rafId = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      const t = clock.getElapsedTime();
      group.rotation.y = t * 0.22;
      core.rotation.x = t * 0.35;
      core.rotation.y = t * 0.5;
      sheets.forEach((s) => {
        s.mesh.position.y = s.baseY + Math.sin(t * 1.4 + s.phase) * 0.12;
      });
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(animate);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      resizeObs.disconnect();
      sheetGeo.dispose();
      coreGeo.dispose();
      coreMat.dispose();
      particleGeo.dispose();
      particleMat.dispose();
      renderer.dispose();
    };
  }, []);

  if (fallbackMode) {
    return (
      <div className="h-full w-full rounded-2xl glass-surface flex items-center justify-center p-8 text-center">
        <div>
          <div className="text-sm font-semibold text-[#22C7B8] uppercase tracking-wider">
            Visual Document Intelligence Engine
          </div>
          <p className="text-xs text-[#94A3B8] mt-2">
            PDF Pages → Patram 1.5 → Atomic Chunks → Hybrid Retrieval → Grounded Citations
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className="h-full w-full rounded-2xl overflow-hidden border border-[#263449] bg-[#070B14]/80"
    />
  );
}
