"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Line, Sparkles } from "@react-three/drei";
import * as THREE from "three";

function DocumentSheet({
  position,
  rotation,
  color,
  delay = 0,
}: {
  position: [number, number, number];
  rotation: [number, number, number];
  color: string;
  delay?: number;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  useFrame((state) => {
    if (!meshRef.current) return;
    meshRef.current.rotation.y =
      rotation[1] + Math.sin(state.clock.elapsedTime * 0.55 + delay) * 0.12;
  });

  return (
    <Float speed={1.6} rotationIntensity={0.25} floatIntensity={0.5}>
      <mesh ref={meshRef} position={position} rotation={rotation}>
        <boxGeometry args={[1.35, 1.8, 0.04]} />
        <meshStandardMaterial
          color={color}
          roughness={0.25}
          metalness={0.35}
          transparent
          opacity={0.92}
        />
      </mesh>
    </Float>
  );
}

function IntelligenceCore() {
  const coreRef = useRef<THREE.Group>(null);
  useFrame((state) => {
    if (!coreRef.current) return;
    coreRef.current.rotation.y = state.clock.elapsedTime * 0.22;
  });

  const connections: Array<[[number, number, number], [number, number, number]]> = useMemo(
    () => [
      [[-2.1, 0.5, -0.4], [0, 0.1, 0.4]],
      [[2.1, -0.2, -0.3], [0, 0.1, 0.4]],
      [[-1.4, -1.0, 0.3], [0, 0.1, 0.4]],
      [[1.5, 1.0, 0.2], [0, 0.1, 0.4]],
    ],
    []
  );

  return (
    <group ref={coreRef}>
      <DocumentSheet position={[-2.1, 0.5, -0.4]} rotation={[0.1, 0.4, -0.08]} color="#1E293B" delay={0} />
      <DocumentSheet position={[2.1, -0.2, -0.3]} rotation={[-0.1, -0.4, 0.06]} color="#172554" delay={1.2} />
      <DocumentSheet position={[-1.4, -1.0, 0.3]} rotation={[0.15, 0.25, 0.05]} color="#134E4A" delay={2.1} />
      <DocumentSheet position={[1.5, 1.0, 0.2]} rotation={[-0.12, -0.2, -0.05]} color="#1E3A8A" delay={3.0} />

      <Float speed={2.2} floatIntensity={0.35}>
        <mesh position={[0, 0.1, 0.4]}>
          <octahedronGeometry args={[0.62, 0]} />
          <meshStandardMaterial
            color="#5B8CFF"
            emissive="#22C7B8"
            emissiveIntensity={0.55}
            wireframe
          />
        </mesh>
      </Float>

      {connections.map((pts, i) => (
        <Line key={i} points={pts} color="#22C7B8" lineWidth={1.2} transparent opacity={0.55} />
      ))}

      <Sparkles count={45} scale={6} size={1.8} speed={0.35} color="#5B8CFF" />
    </group>
  );
}

export function HeroScene3D() {
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(mq.matches);
    const onChange = (e: MediaQueryListEvent) => setReducedMotion(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  if (reducedMotion) {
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
    <div className="h-full w-full rounded-2xl overflow-hidden border border-[#263449] bg-[#070B14]/80">
      <Canvas camera={{ position: [0, 0.2, 5.4], fov: 45 }} dpr={[1, 1.75]}>
        <ambientLight intensity={0.65} />
        <directionalLight position={[4, 5, 4]} intensity={1.3} color="#93B4FF" />
        <pointLight position={[-3, -2, 3]} intensity={0.9} color="#22C7B8" />
        <IntelligenceCore />
      </Canvas>
    </div>
  );
}
