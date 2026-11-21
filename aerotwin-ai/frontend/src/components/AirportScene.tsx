"use client";
import React, { useEffect, useRef, useState, Component } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Html, OrbitControls } from "@react-three/drei";
import {
  Group,
  Vector3,
  MathUtils,
  CanvasTexture,
  SRGBColorSpace,
  DoubleSide,
} from "three";
import { Flight, SceneProps, gateColor } from "@/lib/twin";

type V = [number, number, number];
function Block({ p, d, c, rot = 0 }: { p: V; d: V; c: string; rot?: number }) {
  return (
    <mesh position={p} rotation-y={rot}>
      <boxGeometry args={d} />
      <meshStandardMaterial color={c} />
    </mesh>
  );
}
function Sign({
  text,
  p,
  width,
  flat = false,
}: {
  text: string;
  p: V;
  width: number;
  flat?: boolean;
}) {
  const texture = React.useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 96;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "#152936";
    ctx.fillRect(0, 0, 512, 96);
    ctx.fillStyle = "#e6f3e9";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold 56px sans-serif";
    ctx.fillText(text, 256, 50, 490);
    const tex = new CanvasTexture(canvas);
    tex.colorSpace = SRGBColorSpace;
    return tex;
  }, [text]);
  useEffect(() => () => texture.dispose(), [texture]);
  return (
    <mesh
      position={p}
      rotation={flat ? [-Math.PI / 2, 0, Math.PI] : [0, Math.PI, 0]}
    >
      <planeGeometry args={[width, (width * 96) / 512]} />
      <meshBasicMaterial map={texture} side={DoubleSide} />
    </mesh>
  );
}
function Label({ text }: { text: string }) {
  return (
    <Html center position={[0, 2.2, 0]} style={{ pointerEvents: "none" }}>
      <span className="maplabel">{text}</span>
    </Html>
  );
}
function Aircraft({
  f,
  select,
  selected,
  interval,
}: {
  f: Flight;
  select: (s: string) => void;
  selected: boolean;
  interval: number;
}) {
  const ref = useRef<Group>(null),
    start = useRef(new Vector3()),
    end = useRef(new Vector3()),
    elapsed = useRef(0),
    first = useRef(true);
  const [hover, setHover] = useState(false);
  useEffect(() => {
    if (!ref.current) return;
    end.current.set(f.x!, 0.58, f.z!);
    if (first.current) {
      ref.current.position.copy(end.current);
      first.current = false;
    }
    start.current.copy(ref.current.position);
    elapsed.current = 0;
  }, [f.x, f.z]);
  useFrame((_, dt) => {
    if (!ref.current) return;
    elapsed.current += dt;
    ref.current.position.lerpVectors(
      start.current,
      end.current,
      Math.min(1, elapsed.current / interval),
    );
    const delta = f.heading - ref.current.rotation.y;
    ref.current.rotation.y +=
      Math.atan2(Math.sin(delta), Math.cos(delta)) * Math.min(1, dt * 9);
  });
  const accent = f.delay ? "#ffb545" : selected ? "#8affbb" : "#20b8d0";
  return (
    <group
      ref={ref}
      onClick={(e) => {
        e.stopPropagation();
        select(f.id);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHover(true);
      }}
      onPointerOut={() => setHover(false)}
    >
      <mesh scale={[0.47, 0.49, 2.65]}>
        <sphereGeometry args={[1, 16, 12]} />
        <meshStandardMaterial
          color="#eff4f5"
          metalness={0.22}
          roughness={0.35}
        />
      </mesh>
      {[-1, 1].map((side) => (
        <group key={side}>
          <Block
            p={[side * 1.3, 0.03, -0.17]}
            d={[2.7, 0.13, 0.69]}
            c="#b6cbd7"
            rot={side * 0.28}
          />
          <Block
            p={[side * 0.65, 0.16, -1.85]}
            d={[1.36, 0.1, 0.42]}
            c={accent}
            rot={side * 0.26}
          />
          <mesh position={[side * 0.95, -0.19, 0.07]} rotation-x={Math.PI / 2}>
            <cylinderGeometry args={[0.18, 0.2, 0.77, 10]} />
            <meshStandardMaterial color="#446474" />
          </mesh>
        </group>
      ))}
      <Block p={[0, 0.55, -1.81]} d={[0.13, 0.91, 0.81]} c={accent} />
      <mesh position={[0, 0.27, 1.72]} scale={[0.31, 0.22, 0.42]}>
        <sphereGeometry args={[1, 12, 8]} />
        <meshStandardMaterial color="#19384a" />
      </mesh>
      {(hover || selected) && <Label text={f.id + " · " + f.status} />}
    </group>
  );
}
function Camera({ focus, reset }: { focus: V | null; reset: number }) {
  const controls = useRef<React.ComponentRef<typeof OrbitControls>>(null),
    goal = useRef<{ eye: Vector3; target: Vector3 } | null>(null);
  const cam = useThree((x) => x.camera);
  const lastReset = useRef(reset);
  useEffect(() => {
    const overview = lastReset.current !== reset || !focus;
    lastReset.current = reset;
    const target = overview ? new Vector3(0, 0, 0) : new Vector3(...focus!);
    goal.current = {
      target,
      eye: target
        .clone()
        .add(overview ? new Vector3(-20, 43, -58) : new Vector3(10, 15, 17)),
    };
  }, [focus, reset]);
  useFrame((_, dt) => {
    if (!goal.current || !controls.current) return;
    const { eye, target } = goal.current,
      blend = 1 - Math.exp(-5 * dt);
    cam.position.lerp(eye, blend);
    controls.current.target.lerp(target, blend);
    controls.current.update();
    if (cam.position.distanceTo(eye) < 0.02) goal.current = null;
  });
  return (
    <OrbitControls
      ref={controls}
      makeDefault
      enableDamping
      onStart={() => {
        goal.current = null;
      }}
      minDistance={7}
      maxDistance={125}
      maxPolarAngle={Math.PI / 2.08}
    />
  );
}
function RenderMeter({ report }: { report: (fps: number) => void }) {
  const previous = useRef({ time: 0, frame: 0 });
  useFrame(({ gl, clock }) => {
    const elapsed = clock.elapsedTime - previous.current.time;
    if (elapsed >= 2) {
      report(
        Math.round((gl.info.render.frame - previous.current.frame) / elapsed),
      );
      previous.current = {
        time: clock.elapsedTime,
        frame: gl.info.render.frame,
      };
    }
  });
  return null;
}
function Airfield(props: SceneProps) {
  const { s, night, select, selected, aircraft, stands, filter, reset } = props;
  const [hover, setHover] = useState("");
  // Capture the focus point on selection; later frames leave the operator free to orbit.
  const focus = React.useMemo<V | null>(() => {
    const object = [...s.gates, ...s.flights].find((o) => o.id === selected);
    return object && object.x !== null && object.z !== null
      ? [object.x, 0, object.z]
      : selected === "Terminal"
        ? [0, 1, 13]
        : selected === "Runway"
          ? [0, 0, -12]
          : selected === "Tower"
            ? [28, 4, 10]
            : null;
  }, [selected, s.session]);
  const road = night ? "#333d50" : "#596370";
  return (
    <>
      <color attach="background" args={[night ? "#101e30" : "#8eacb7"]} />
      <hemisphereLight
        args={[
          night ? "#9cbde2" : "#e4faff",
          night ? "#233647" : "#6c8373",
          night ? 1.2 : 2.2,
        ]}
      />
      <directionalLight position={[-18, 37, 13]} intensity={night ? 1 : 2.5} />
      <Block
        p={[0, -0.6, 0]}
        d={[94, 1, 54]}
        c={night ? "#214145" : "#73938a"}
      />
      <Block p={[0, 0, 0]} d={[56, 0.12, 13]} c={road} />
      <group
        onClick={(e) => {
          e.stopPropagation();
          select("Runway");
        }}
      >
        <Block p={[0, 0.04, -12]} d={[82, 0.12, 6.8]} c="#293542" />
        {Array.from({ length: 16 }, (_, i) => (
          <Block
            key={i}
            p={[-36 + i * 4.8, 0.12, -12]}
            d={[2.5, 0.025, 0.13]}
            c="#f1ede0"
          />
        ))}
      </group>
      {[-1, 1].map((k) => (
        <group key={k}>
          {Array.from({ length: 19 }, (_, i) => (
            <mesh key={i} position={[-39 + 4.3 * i, 0.17, -12 + k * 3.25]}>
              <boxGeometry args={[0.19, 0.1, 0.11]} />
              <meshBasicMaterial color={night ? "#a9f3ff" : "white"} />
            </mesh>
          ))}
          {Array.from({ length: 6 }, (_, i) => (
            <Block
              key={"m" + i}
              p={[k * 37, 0.14, -14 + i * 0.78]}
              d={[2, 0.03, 0.35]}
              c="#ecf3f3"
            />
          ))}
        </group>
      ))}
      <Block p={[-28, 0.06, -7.5]} d={[3, 0.15, 10]} c={road} />
      <Block p={[-3, 0.15, -3]} d={[51, 0.05, 0.09]} c="#efca71" />
      <Block p={[-28, 0.16, -7.5]} d={[0.09, 0.05, 9]} c="#efca71" />
      <Sign text="09" p={[-33, 0.16, -12]} width={3.8} flat />
      <Sign text="27" p={[33, 0.16, -12]} width={3.8} flat />
      <Block p={[0, 0.04, 20]} d={[83, 0.1, 2.6]} c="#425363" />
      <group
        onClick={(e) => {
          e.stopPropagation();
          select("Terminal");
        }}
      >
        {Object.entries(s.zones).map(([zone, people], i) => (
          <group
            key={zone}
            position={[(i - 1) * 14, 0, 13]}
            onClick={(e) => {
              e.stopPropagation();
              select(zone);
            }}
          >
            <Block
              p={[0, 4.13, -2.4]}
              d={[8, 0.1, 0.35]}
              c={people >= s.thresholds.queue ? "#ff816e" : "#69d8c8"}
            />
          </group>
        ))}
        <Sign text="AEROTWIN   /   TERMINAL 1" p={[0, 3.65, 9.06]} width={11} />
        <Block p={[0, 1.8, 13]} d={[49, 3.6, 7]} c="#5f869d" />
        {Array.from({ length: 13 }, (_, i) => (
          <group key={i}>
            <Block
              p={[-23 + i * 3.8, 2.15, 9.45]}
              d={[3.5, 2.15, 0.16]}
              c={night ? "#75b4bf" : "#204c61"}
            />
            <Block
              p={[-23 + i * 3.8, 3.88, 13]}
              d={[3.69, 0.46, 8.3]}
              c="#c5d5d7"
            />
          </group>
        ))}
        {Array.from({ length: 6 }, (_, i) => (
          <group key={i}>
            <Block
              p={[-20 + i * 8, 4.25, 13.8]}
              d={[3.8, 0.58, 1.7]}
              c="#8296a2"
            />
            <Block
              p={[-20 + i * 8, 2.1, 9.3]}
              d={[0.15, 3.5, 0.2]}
              c="#d3e2de"
            />
          </group>
        ))}
      </group>
      <group
        position={[s.vehicle.x, 0, s.vehicle.z]}
        onClick={(e) => {
          e.stopPropagation();
          select("TUG-1");
        }}
      >
        <Block p={[0, 0.4, 0]} d={[1.8, 0.6, 0.9]} c="#f0ad56" />
        <Block p={[0.45, 0.81, 0]} d={[0.62, 0.36, 0.8]} c="#c0e2e7" />
      </group>
      <Sign text="CARGO" p={[-33, 1.55, 8.94]} width={5} />
      <Block p={[-33, 1.1, 12]} d={[10, 2.2, 6]} c="#8a989e" />
      <group
        position={[28, 0, 10]}
        onClick={(e) => {
          e.stopPropagation();
          select("Tower");
        }}
      >
        <mesh position={[0, 3, 0]}>
          <cylinderGeometry args={[0.7, 1.15, 6, 8]} />
          <meshStandardMaterial color="#c4cfd3" />
        </mesh>
        <mesh position={[0, 6.4, 0]}>
          <cylinderGeometry args={[1.8, 1.3, 1.4, 8]} />
          <meshStandardMaterial color="#477386" />
        </mesh>
        <Block p={[0, 7.2, 0]} d={[3.3, 0.23, 3.3]} c="#d7e9eb" />
        <Block p={[0, 7.9, 0]} d={[0.09, 1.4, 0.09]} c="#b9d1dc" />
      </group>
      {stands &&
        s.gates.map((g) => (
          <group
            key={g.id}
            position={[g.x, 0, g.z]}
            onClick={(e) => {
              e.stopPropagation();
              select(g.id);
            }}
            onPointerOver={(e) => {
              e.stopPropagation();
              setHover(g.id);
            }}
            onPointerOut={() => setHover("")}
          >
            <Sign text={g.id} p={[0, 0.21, -2.6]} width={3.5} flat />
            <Block p={[0, 0.09, 0]} d={[6.6, 0.08, 6]} c="#424e5d" />
            <Block p={[0, 0.16, -1.7]} d={[0.1, 0.04, 8.2]} c="#efca71" />
            <Block
              p={[0, 0.18, 2.75]}
              d={[6, 0.06, 0.18]}
              c={gateColor(s, g)}
            />
            <Block p={[1.3, 1.1, 4]} d={[1, 0.9, 3.1]} c="#a8bdcb" />
            {(hover === g.id || selected === g.id) && (
              <Label
                text={g.id + " · " + (g.occupant || g.reserved || "Available")}
              />
            )}
          </group>
        ))}
      {aircraft &&
        s.flights
          .filter(
            (f) => f.x !== null && (filter === "All" || f.status === filter),
          )
          .map((f) => (
            <Aircraft
              key={s.session + f.id}
              f={f}
              selected={selected === f.id}
              select={select}
              interval={1 / s.speed}
            />
          ))}
      <Camera focus={focus} reset={reset} />
    </>
  );
}
export function SurfaceMap({
  s,
  select,
  aircraft,
  stands,
  filter,
}: SceneProps) {
  return (
    <svg
      className="surface"
      viewBox="-46 -24 92 53"
      aria-label="Interactive two dimensional airport surface"
    >
      <rect x="-42" y="-15" width="84" height="6" fill="#657387" />
      <path
        d="M-39 -12 H39"
        stroke="white"
        strokeDasharray="2 1"
        strokeWidth=".3"
      />
      <path d="M-28 -12 V-3 H22" stroke="#657387" strokeWidth="2" fill="none" />
      <rect x="-25" y="10" width="50" height="7" fill="#7295a7" />
      {stands &&
        s.gates.map((g) => (
          <g key={g.id} onClick={() => select(g.id)}>
            <title>{g.id}</title>
            <rect
              x={g.x - 3}
              y={g.z - 2}
              width="6"
              height="5"
              fill={gateColor(s, g)}
            />
            <text x={g.x} y="9" textAnchor="middle" fontSize="1.8" fill="white">
              {g.id}
            </text>
          </g>
        ))}
      {aircraft &&
        s.flights
          .filter(
            (f) => f.x !== null && (filter === "All" || filter === f.status),
          )
          .map((f) => (
            <g
              key={f.id}
              transform={
                "translate(" +
                f.x +
                " " +
                f.z +
                ") rotate(" +
                -MathUtils.radToDeg(f.heading) +
                ")"
              }
              onClick={() => select(f.id)}
            >
              <title>{f.id}</title>
              <path
                d="M0 2 L.35 .5 2 -.3 2 -.6 .3 -.3 .2 -1.5 .7 -2 0 -1.8 -.7 -2 -.2 -1.5 -.3 -.3 -2 -.6 -2 -.3 -.35 .5Z"
                fill={f.delay ? "#ffba59" : "white"}
              />
            </g>
          ))}
    </svg>
  );
}
class Boundary extends Component<
  { children: React.ReactNode; fallback: React.ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}
export default function AirportScene(p: SceneProps) {
  const [flat, setFlat] = useState(false),
    [fps, report] = useState(0);
  const [supported] = useState(() => {
    try {
      const probe = document.createElement("canvas").getContext("webgl2");
      if (!probe) return false;
      probe.getExtension("WEBGL_lose_context")?.loseContext();
      return true;
    } catch {
      return false;
    }
  });
  const fallback = (
    <>
      <span className="warning">WebGL unavailable · 2D surface</span>
      <SurfaceMap {...p} />
    </>
  );
  return (
    <div className="viewport">
      <button className="viewmode" onClick={() => setFlat(!flat)}>
        {flat ? "Show 3D" : "Show 2D"}
      </button>
      {!flat && fps > 0 && <small className="fps">{fps} FPS</small>}
      {flat ? (
        <SurfaceMap {...p} />
      ) : !supported ? (
        fallback
      ) : (
        <Boundary fallback={fallback}>
          <Canvas
            dpr={[1, 1.5]}
            camera={{ position: [-20, 43, -58], fov: 46 }}
            fallback={fallback}
          >
            <Airfield {...p} />
            <RenderMeter report={report} />
          </Canvas>
        </Boundary>
      )}
    </div>
  );
}
