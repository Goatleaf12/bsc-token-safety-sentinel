import {Composition} from "remotion";
import {SCENES, SentinelDemo} from "./Scenes";

const FPS = 30;
const TOTAL_SECONDS =
  SCENES.title + SCENES.usdt + SCENES.obuma + SCENES.kill + SCENES.closing;

export const MyComposition = () => {
  return (
    <Composition
      id="SentinelDemo"
      component={SentinelDemo}
      durationInFrames={Math.round(TOTAL_SECONDS * FPS)}
      fps={FPS}
      width={1920}
      height={1080}
    />
  );
};
