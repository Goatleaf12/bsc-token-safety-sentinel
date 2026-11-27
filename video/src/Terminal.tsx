import React from "react";
import {interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import type {LogLine} from "./data";

const MONO = "'DejaVu Sans Mono', 'Courier New', monospace";

const STEP_COLORS: Record<string, string> = {
  VALIDATE: "#79c0ff",
  CONTRACT: "#79c0ff",
  PAIR: "#79c0ff",
  LIQUIDITY: "#7ee787",
  SELL_SIM: "#7ee787",
  HONEYPOT: "#ffa657",
  HOLDERS: "#ffa657",
  CONTEXT: "#d2a8ff",
  VERDICT: "#f0f6fc",
  RUN: "#8b949e",
  WATCH: "#8b949e",
};

function renderLine(text: string): React.ReactNode {
  // [timestamp] [STEP] rest
  const m = text.match(/^(\[[^\]]+\])\s(\[[^\]]+\])\s(.*)$/);
  if (!m) return <span style={{color: "#e6edf3"}}>{text}</span>;
  const [, ts, tag, rest] = m;
  const step = tag.slice(1, -1);
  const color = STEP_COLORS[step] ?? "#79c0ff";
  let restNode: React.ReactNode = rest;
  if (step === "VERDICT") {
    const vm = rest.match(/^(.*?->\s)(CAUTION|DANGER|SAFE|INVALID)(.*)$/);
    if (vm) {
      const vColor =
        vm[2] === "DANGER" || vm[2] === "INVALID"
          ? "#ff7b72"
          : vm[2] === "CAUTION"
            ? "#e3b341"
            : "#7ee787";
      restNode = (
        <>
          {vm[1]}
          <span style={{color: vColor, fontWeight: 700}}>{vm[2]}</span>
          {vm[3]}
        </>
      );
    }
  }
  if (rest.includes("killed by kill switch")) {
    restNode = <span style={{color: "#ff7b72", fontWeight: 700}}>{rest}</span>;
  }
  return (
    <>
      <span style={{color: "#6e7681"}}>{ts} </span>
      <span style={{color, fontWeight: 700}}>{tag} </span>
      <span style={{color: "#e6edf3"}}>{restNode}</span>
    </>
  );
}

export const Terminal: React.FC<{
  title: string;
  command: string;
  lines: LogLine[];
  /** video-seconds per real second */
  speed: number;
  /** seconds spent typing the command */
  typeSeconds?: number;
  fontSize?: number;
  height?: number | string;
}> = ({title, command, lines, speed, typeSeconds = 2.2, fontSize = 27, height}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const now = frame / fps;

  const typeChars = Math.floor(
    interpolate(now, [0.4, 0.4 + typeSeconds], [0, command.length], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }),
  );
  const typed = command.slice(0, typeChars);
  const runStart = 0.4 + typeSeconds + 0.3;
  const visible = lines.filter((l) => now >= runStart + l.t * speed);
  const running = now < runStart + (lines[lines.length - 1]?.t ?? 0) * speed;
  const cursorOn = Math.floor(now * 2) % 2 === 0;

  return (
    <div
      style={{
        backgroundColor: "#0d1117",
        border: "1px solid #30363d",
        borderRadius: 14,
        overflow: "hidden",
        height: height ?? "100%",
        display: "flex",
        flexDirection: "column",
        boxShadow: "0 18px 50px rgba(0,0,0,0.55)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: "12px 18px",
          backgroundColor: "#161b22",
          borderBottom: "1px solid #30363d",
        }}
      >
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#ff5f57"}} />
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#febc2e"}} />
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#28c840"}} />
        <div
          style={{
            marginLeft: 14,
            fontFamily: MONO,
            fontSize: 20,
            color: "#8b949e",
          }}
        >
          {title}
        </div>
      </div>
      <div
        style={{
          padding: "22px 26px",
          fontFamily: MONO,
          fontSize,
          lineHeight: 1.55,
          whiteSpace: "pre-wrap",
          wordBreak: "break-all",
          flex: 1,
        }}
      >
        <div>
          <span style={{color: "#7ee787"}}>$ </span>
          <span style={{color: "#e6edf3"}}>{typed}</span>
          {typeChars < command.length && cursorOn ? (
            <span style={{color: "#e6edf3"}}>▌</span>
          ) : null}
        </div>
        {visible.map((l, i) => (
          <div key={i}>{renderLine(l.text)}</div>
        ))}
        {running && typeChars >= command.length ? (
          <div>
            <span style={{color: "#8b949e"}}>{cursorOn ? "▌" : " "}</span>
          </div>
        ) : null}
      </div>
    </div>
  );
};

/** Small terminal that types a short command and shows fixed output lines. */
export const MiniTerminal: React.FC<{
  title: string;
  command: string;
  output: string[];
  /** scene-second at which typing starts */
  startAt: number;
  fontSize?: number;
  height?: number | string;
}> = ({title, command, output, startAt, fontSize = 25, height}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const now = frame / fps;
  const local = now - startAt;
  const typeSeconds = 1.6;
  const typeChars = Math.floor(
    interpolate(local, [0, typeSeconds], [0, command.length], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }),
  );
  const showOutput = local >= typeSeconds + 0.3;
  const cursorOn = Math.floor(now * 2) % 2 === 0;

  return (
    <div
      style={{
        backgroundColor: "#0d1117",
        border: "1px solid #30363d",
        borderRadius: 14,
        overflow: "hidden",
        height: height ?? "100%",
        display: "flex",
        flexDirection: "column",
        boxShadow: "0 18px 50px rgba(0,0,0,0.55)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          padding: "12px 18px",
          backgroundColor: "#161b22",
          borderBottom: "1px solid #30363d",
        }}
      >
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#ff5f57"}} />
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#febc2e"}} />
        <div style={{width: 14, height: 14, borderRadius: 7, backgroundColor: "#28c840"}} />
        <div
          style={{
            marginLeft: 14,
            fontFamily: MONO,
            fontSize: 20,
            color: "#8b949e",
          }}
        >
          {title}
        </div>
      </div>
      <div
        style={{
          padding: "20px 26px",
          fontFamily: MONO,
          fontSize,
          lineHeight: 1.55,
          whiteSpace: "pre-wrap",
          wordBreak: "break-all",
          flex: 1,
        }}
      >
        {local >= 0 ? (
          <div>
            <span style={{color: "#7ee787"}}>$ </span>
            <span style={{color: "#e6edf3"}}>{command.slice(0, typeChars)}</span>
            {typeChars < command.length && cursorOn ? (
              <span style={{color: "#e6edf3"}}>▌</span>
            ) : null}
          </div>
        ) : null}
        {showOutput
          ? output.map((line, i) => (
              <div key={i} style={{color: "#e6edf3"}}>
                {line.includes('"state": "killed"') ? (
                  <>
                    {'  "state": '}
                    <span style={{color: "#ff7b72", fontWeight: 700}}>"killed"</span>
                    {","}
                  </>
                ) : line.includes('"last_event": "killed"') ? (
                  <>
                    {'  "last_event": '}
                    <span style={{color: "#ff7b72", fontWeight: 700}}>"killed"</span>
                    {","}
                  </>
                ) : (
                  line
                )}
              </div>
            ))
          : null}
      </div>
    </div>
  );
};
