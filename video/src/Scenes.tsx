import React from "react";
import {
  AbsoluteFill,
  interpolate,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {KILL_RUN, OBUMA_RUN, USDT_RUN, type LogLine} from "./data";
import {MiniTerminal, Terminal} from "./Terminal";

const SANS = "'DejaVu Sans', 'Helvetica Neue', Arial, sans-serif";

const BG: React.CSSProperties = {
  background:
    "radial-gradient(1200px 700px at 50% 30%, #16202e 0%, #0a0e14 60%, #06090f 100%)",
  fontFamily: SANS,
};

const fadeIn = (frame: number, fps: number, startS: number, durS = 0.6) =>
  interpolate(frame, [startS * fps, (startS + durS) * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

const SceneHeader: React.FC<{kicker: string; title: string; sub: string}> = ({
  kicker,
  title,
  sub,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <div style={{opacity: fadeIn(frame, fps, 0.1)}}>
      <div
        style={{
          fontSize: 24,
          letterSpacing: 4,
          color: "#58a6ff",
          fontWeight: 700,
        }}
      >
        {kicker}
      </div>
      <div
        style={{
          fontSize: 52,
          fontWeight: 800,
          color: "#f0f6fc",
          marginTop: 8,
          lineHeight: 1.15,
        }}
      >
        {title}
      </div>
      <div style={{fontSize: 28, color: "#9fb3c8", marginTop: 8}}>{sub}</div>
    </div>
  );
};

const VerdictChip: React.FC<{
  label: string;
  color: string;
  appearAtS: number;
}> = ({label, color, appearAtS}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const op = fadeIn(frame, fps, appearAtS, 0.5);
  const scale = interpolate(
    frame,
    [appearAtS * fps, (appearAtS + 0.5) * fps],
    [0.85, 1],
    {extrapolateLeft: "clamp", extrapolateRight: "clamp"},
  );
  return (
    <div
      style={{
        position: "absolute",
        right: 70,
        bottom: 64,
        opacity: op,
        scale,
        backgroundColor: "#0d1117",
        border: `2px solid ${color}`,
        borderRadius: 14,
        padding: "16px 26px",
        fontSize: 34,
        fontWeight: 800,
        color,
        boxShadow: "0 14px 40px rgba(0,0,0,0.6)",
      }}
    >
      {label}
    </div>
  );
};

export const TitleScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{...BG, justifyContent: "center", alignItems: "center"}}>
      <div style={{textAlign: "center", opacity: fadeIn(frame, fps, 0.2, 0.8)}}>
        <div style={{fontSize: 26, letterSpacing: 5, color: "#58a6ff", fontWeight: 700}}>
          AGENTWARE 2026 · TRACK T6 OPEN
        </div>
        <div style={{fontSize: 96, fontWeight: 800, color: "#f0f6fc", marginTop: 22}}>
          BSC Token Safety Sentinel
        </div>
        <div style={{fontSize: 36, color: "#9fb3c8", marginTop: 20}}>
          Unattended, read-only token screening — trigger to verdict, no human in the loop
        </div>
        <div style={{fontSize: 26, color: "#6e7681", marginTop: 34}}>
          Real terminal output from live BSC mainnet runs · 2026-11-27 (UTC)
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const RunScene: React.FC<{
  kicker: string;
  title: string;
  sub: string;
  command: string;
  lines: LogLine[];
  speed: number;
  verdictLabel: string;
  verdictColor: string;
}> = ({kicker, title, sub, command, lines, speed, verdictLabel, verdictColor}) => {
  const verdictLine = lines.find((l) => l.text.includes("[VERDICT]"));
  const verdictAtS = 0.4 + 2.2 + 0.3 + (verdictLine?.t ?? 0) * speed;
  return (
    <AbsoluteFill style={{...BG, padding: "56px 70px"}}>
      <SceneHeader kicker={kicker} title={title} sub={sub} />
      <div style={{flex: 1, marginTop: 34}}>
        <Terminal
          title="sentinel — live run (BSC mainnet, read-only)"
          command={command}
          lines={lines}
          speed={speed}
        />
      </div>
      <VerdictChip label={verdictLabel} color={verdictColor} appearAtS={verdictAtS} />
    </AbsoluteFill>
  );
};

export const KillScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const now = frame / fps;
  // Main terminal: typing 2.2s + VALIDATE at ~2.9s; killed line at 2.9 + 12*0.55 ≈ 9.5s.
  // Stop terminal starts typing at 6.5s, output at ~8.4s. Status panel after killed.
  const showStatus = now >= 11.5;
  return (
    <AbsoluteFill style={{...BG, padding: "56px 70px"}}>
      <SceneHeader
        kicker="RUN 3 / 3 — KILL SWITCH"
        title="One command stops everything"
        sub="sentinel stop mid-run: no new calls start, the stop is written to the trace, exit code 130"
      />
      <div style={{flex: 1, marginTop: 30, display: "flex", flexDirection: "column", gap: 26}}>
        <div style={{flex: 1.15}}>
          <Terminal
            title="terminal 1 — sentinel check (running unattended)"
            command={KILL_RUN.command}
            lines={KILL_RUN.lines}
            speed={0.55}
            fontSize={26}
          />
        </div>
        <div style={{flex: 1, display: "flex", gap: 26}}>
          <div style={{flex: 1}}>
            <MiniTerminal
              title="terminal 2 — operator"
              command={KILL_RUN.stopCommand}
              output={[KILL_RUN.stopOutput]}
              startAt={6.5}
              fontSize={25}
            />
          </div>
          <div style={{flex: 1}}>
            {showStatus ? (
              <MiniTerminal
                title="status.json — live monitoring"
                command="cat status.json"
                output={KILL_RUN.statusLines.slice(1)}
                startAt={11.5}
                fontSize={24}
              />
            ) : (
              <div
                style={{
                  height: "100%",
                  border: "1px dashed #30363d",
                  borderRadius: 14,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "#6e7681",
                  fontSize: 24,
                  fontFamily: SANS,
                }}
              >
                status.json — waiting for run state…
              </div>
            )}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ClosingScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const lines = [
    "Verdicts computed in code from measured on-chain data — never from website claims",
    "No signing capability exists in the codebase: the agent physically cannot move funds",
    "Every run leaves a full JSONL audit trace (traces/) — including honest INVALID runs",
    "A SAFE verdict means “passed these checks at this block”, not “guaranteed safe”",
  ];
  return (
    <AbsoluteFill style={{...BG, justifyContent: "center", padding: "0 140px"}}>
      <div style={{opacity: fadeIn(frame, fps, 0.1)}}>
        <div style={{fontSize: 24, letterSpacing: 4, color: "#58a6ff", fontWeight: 700}}>
          WHAT YOU JUST SAW
        </div>
        <div style={{fontSize: 56, fontWeight: 800, color: "#f0f6fc", marginTop: 10}}>
          Screened before money goes in
        </div>
      </div>
      <div style={{marginTop: 44, display: "flex", flexDirection: "column", gap: 26}}>
        {lines.map((l, i) => (
          <div
            key={i}
            style={{
              fontSize: 32,
              color: "#c9d6e3",
              opacity: fadeIn(frame, fps, 0.8 + i * 1.1),
              lineHeight: 1.4,
            }}
          >
            <span style={{color: "#7ee787", fontWeight: 700}}>▸ </span>
            {l}
          </div>
        ))}
      </div>
      <div
        style={{
          marginTop: 52,
          fontSize: 26,
          color: "#6e7681",
          opacity: fadeIn(frame, fps, 5.6),
        }}
      >
        BSC Token Safety Sentinel · Agentware 2026 (Hackathon Raptors) · MIT
      </div>
    </AbsoluteFill>
  );
};

// Scene durations in seconds (30 fps).
export const SCENES = {
  title: 5,
  usdt: 44, // typing 2.9 + 48s real * 0.75 = 36 + hold
  obuma: 51, // typing 2.9 + 61s real * 0.7 = 42.7 + hold
  kill: 22,
  closing: 9,
};

export const SentinelDemo: React.FC = () => {
  const {fps} = useVideoConfig();
  const s = (sec: number) => Math.round(sec * fps);
  const t1 = SCENES.title;
  const t2 = t1 + SCENES.usdt;
  const t3 = t2 + SCENES.obuma;
  const t4 = t3 + SCENES.kill;
  return (
    <AbsoluteFill style={{backgroundColor: "#06090f"}}>
      <Sequence from={0} durationInFrames={s(SCENES.title)}>
        <TitleScene />
      </Sequence>
      <Sequence from={s(t1)} durationInFrames={s(SCENES.usdt)}>
        <RunScene
          kicker="RUN 1 / 3 — HEALTHY TOKEN"
          title="USDT: deep liquidity, clean sell"
          sub="15,174.9 WBNB real reserves on two RPC hosts — caution only for mintable supply + unrenounced ownership"
          command={USDT_RUN.command}
          lines={USDT_RUN.lines}
          speed={0.75}
          verdictLabel="VERDICT: CAUTION"
          verdictColor="#e3b341"
        />
      </Sequence>
      <Sequence from={s(t2)} durationInFrames={s(SCENES.obuma)}>
        <RunScene
          kicker="RUN 2 / 3 — RUGGED TOKEN"
          title="OBUMA: liquidity pulled, pool dry"
          sub="Aggregators still showed stale “alive” figures — on-chain reserves say 0.0001 WBNB"
          command={OBUMA_RUN.command}
          lines={OBUMA_RUN.lines}
          speed={0.7}
          verdictLabel="VERDICT: DANGER"
          verdictColor="#ff7b72"
        />
      </Sequence>
      <Sequence from={s(t3)} durationInFrames={s(SCENES.kill)}>
        <KillScene />
      </Sequence>
      <Sequence from={s(t4)} durationInFrames={s(SCENES.closing)}>
        <ClosingScene />
      </Sequence>
    </AbsoluteFill>
  );
};
