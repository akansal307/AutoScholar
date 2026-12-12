import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { Html, Line, MeshDistortMaterial, OrbitControls, Sparkles, Stars } from '@react-three/drei'
import { Bloom, EffectComposer, Vignette } from '@react-three/postprocessing'
import * as THREE from 'three'
import { AGENTS } from './constants'

const R = 4.5
const tmp = new THREE.Vector3()

function agentPos(i) {
  const a = (i / AGENTS.length) * Math.PI * 2
  return [Math.cos(a) * R, i % 2 ? 0.7 : -0.7, Math.sin(a) * R]
}

function Halo({ radius, color, opacity }) {
  return (
    <mesh>
      <sphereGeometry args={[radius, 32, 32]} />
      <meshBasicMaterial
        color={color}
        transparent
        opacity={opacity}
        blending={THREE.AdditiveBlending}
        depthWrite={false}
        side={THREE.BackSide}
        toneMapped={false}
      />
    </mesh>
  )
}

function Orb({ running }) {
  const ref = useRef()
  useFrame((s) => {
    const t = s.clock.elapsedTime
    const k = running ? 1.15 + Math.sin(t * 4) * 0.08 : 1 + Math.sin(t) * 0.03
    ref.current.scale.lerp(tmp.set(k, k, k), 0.1)
  })
  return (
    <group ref={ref}>
      <mesh>
        <icosahedronGeometry args={[1.2, 24]} />
        <MeshDistortMaterial
          color="#8b6cff"
          emissive="#6a49f0"
          emissiveIntensity={running ? 4 : 2.6}
          distort={running ? 0.28 : 0.16}
          speed={running ? 3 : 1.2}
          roughness={0.15}
          toneMapped={false}
        />
      </mesh>
      <Halo radius={1.7} color="#7c5cff" opacity={running ? 0.35 : 0.2} />
      <Halo radius={2.4} color="#5b3fd9" opacity={running ? 0.16 : 0.08} />
    </group>
  )
}

function Beam({ to, color }) {
  const ref = useRef()
  useFrame((s) => {
    if (!ref.current) return
    const p = (s.clock.elapsedTime * 0.9) % 1
    ref.current.position.set(to[0] * (1 - p), to[1] * (1 - p), to[2] * (1 - p))
  })
  return (
    <>
      <Line points={[to, [0, 0, 0]]} color={color} lineWidth={2} transparent opacity={0.55} />
      <mesh ref={ref}>
        <sphereGeometry args={[0.12, 16, 16]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
    </>
  )
}

function Agent({ agent, index, active, done }) {
  const pos = agentPos(index)
  const mesh = useRef()
  const ring = useRef()

  useFrame((s) => {
    const target = active ? 1.7 : done ? 1.1 : 0.8
    mesh.current.scale.lerp(tmp.set(target, target, target), 0.12)
    if (ring.current) {
      const k = 1 + ((s.clock.elapsedTime * 1.2) % 1) * 1.2
      ring.current.scale.set(k, k, k)
      ring.current.material.opacity = 0.7 * (1 - (k - 1) / 1.2)
    }
  })

  return (
    <group position={pos}>
      <mesh ref={mesh}>
        <icosahedronGeometry args={[0.4, 2]} />
        <meshStandardMaterial
          color={agent.color}
          emissive={agent.color}
          emissiveIntensity={active ? 5 : done ? 2.2 : 0.8}
          roughness={0.3}
          toneMapped={false}
        />
      </mesh>
      <Halo radius={0.7} color={agent.color} opacity={active ? 0.4 : done ? 0.18 : 0.08} />
      {active && (
        <mesh ref={ring} rotation-x={Math.PI / 2}>
          <torusGeometry args={[0.6, 0.02, 8, 48]} />
          <meshBasicMaterial color={agent.color} transparent toneMapped={false} />
        </mesh>
      )}
      <Html center position={[0, -0.95, 0]} distanceFactor={11} style={{ pointerEvents: 'none' }}>
        <div className={`agent-label ${active ? 'on' : ''}`} style={{ '--c': agent.color }}>
          {agent.name}
        </div>
      </Html>
    </group>
  )
}

function Orbit({ state }) {
  const g = useRef()
  useFrame((_, dt) => {
    g.current.rotation.y += dt * (state.status === 'running' ? 0.25 : 0.08)
  })
  return (
    <group ref={g}>
      <mesh rotation-x={Math.PI / 2}>
        <torusGeometry args={[R, 0.012, 8, 160]} />
        <meshBasicMaterial color="#3b3f6b" />
      </mesh>
      {AGENTS.map((a, i) => (
        <Agent
          key={a.id}
          agent={a}
          index={i}
          active={state.active === a.id}
          done={state.done.includes(a.id)}
        />
      ))}
      {AGENTS.map(
        (a, i) => state.active === a.id && <Beam key={a.id} to={agentPos(i)} color={a.color} />,
      )}
    </group>
  )
}

function PaperStar({ paper, index }) {
  const ref = useRef()
  const born = useRef(null)
  const [hover, setHover] = useState(false)

  useFrame((s) => {
    if (born.current === null) born.current = s.clock.elapsedTime
    const k = THREE.MathUtils.clamp((s.clock.elapsedTime - born.current - index * 0.3) / 0.7, 0, 1)
    const e = 1 - Math.pow(1 - k, 3)
    ref.current.scale.setScalar(e * (hover ? 1.6 : 1))
  })

  const open = () => {
    if (/^https?:\/\//i.test(paper.url || '')) window.open(paper.url, '_blank', 'noopener')
  }

  return (
    <group position={paper.pos}>
      <mesh
        ref={ref}
        onPointerOver={() => {
          setHover(true)
          document.body.style.cursor = 'pointer'
        }}
        onPointerOut={() => {
          setHover(false)
          document.body.style.cursor = 'auto'
        }}
        onClick={open}
      >
        <icosahedronGeometry args={[0.28, 1]} />
        <meshStandardMaterial color="#dfe3ff" emissive="#8fa0ff" emissiveIntensity={4} toneMapped={false} />
      </mesh>
      {hover && (
        <Html center position={[0, 0.75, 0]} style={{ pointerEvents: 'none' }}>
          <div className="paper-tip">{paper.title}</div>
        </Html>
      )}
    </group>
  )
}

function PaperStars({ papers }) {
  const g = useRef()
  const [showLines, setShowLines] = useState(false)

  const pts = useMemo(() => {
    const n = papers.length
    return papers.map((p, i) => {
      const y = 1 - (i / Math.max(n - 1, 1)) * 2
      const r = Math.sqrt(Math.max(0, 1 - y * y))
      const th = i * 2.399963
      const D = 10
      return { ...p, pos: [Math.cos(th) * r * D, y * D * 0.5, Math.sin(th) * r * D] }
    })
  }, [papers])

  useEffect(() => {
    const id = setTimeout(() => setShowLines(true), papers.length * 300 + 600)
    return () => clearTimeout(id)
  }, [papers])

  useFrame((_, dt) => {
    if (g.current) g.current.rotation.y += dt * 0.03
  })

  return (
    <group ref={g}>
      {pts.map((p, i) => (
        <PaperStar key={i} paper={p} index={i} />
      ))}
      {showLines &&
        pts.flatMap((p, i) =>
          [1, 2]
            .filter((d) => pts[i + d])
            .map((d) => (
              <Line
                key={`${i}-${d}`}
                points={[p.pos, pts[i + d].pos]}
                color="#6d6aff"
                lineWidth={1}
                transparent
                opacity={0.35}
              />
            )),
        )}
    </group>
  )
}

export default function Scene({ state }) {
  const running = state.status === 'running'
  const papers = state.result?.ranking || []

  return (
    <Canvas camera={{ position: [0, 4, 12], fov: 55 }} dpr={[1, 2]}>
      <color attach="background" args={['#05060f']} />
      <ambientLight intensity={0.3} />
      <pointLight position={[0, 0.6, 0]} intensity={40} color="#8b6cff" />
      <Stars radius={70} depth={50} count={4000} factor={4} fade speed={1} />
      <Sparkles count={120} scale={22} size={2} speed={0.4} color="#8b6cff" />
      <group position={[0, 0.6, 0]}>
        <Orb running={running} />
        <Orbit state={state} />
        <PaperStars key={state.runId} papers={papers} />
      </group>
      <OrbitControls
        enablePan={false}
        minDistance={7}
        maxDistance={28}
        autoRotate
        autoRotateSpeed={0.4}
      />
      <EffectComposer>
        <Bloom intensity={1.6} luminanceThreshold={0.4} luminanceSmoothing={0.7} mipmapBlur />
        <Vignette offset={0.2} darkness={0.8} />
      </EffectComposer>
    </Canvas>
  )
}
