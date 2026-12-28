import React, { useEffect, useRef, useState } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Props = {
  /** Path inside Remotion's public/ folder, e.g. "amber-skewed-glow/caption.html" */
  src: string;
  /** Value of data-composition-id on the stage element (optional: auto-detected if omitted) */
  compositionId?: string;
  /** Optional transparent background override for overlaying on top of video */
  transparent?: boolean;
};

type TimelineLike = {
  pause: () => void;
  seek: (t: number, suppressEvents?: boolean) => void;
};

/**
 * Drop-in Remotion wrapper for any AI Video Library HTML/GSAP component.
 * Seeks window.__timelines[id] deterministically on every Remotion frame.
 */
export const LibraryComponent: React.FC<Props> = ({
  src,
  compositionId,
  transparent = false,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const tlRef = useRef<TimelineLike | null>(null);
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender(`Load library component: ${src}`));

  useEffect(() => {
    const iframe = iframeRef.current;
    if (!iframe) return;

    let cancelled = false;
    let pollId: number | undefined;

    const onLoad = () => {
      const win = iframe.contentWindow as
        | (Window & { __timelines?: Record<string, TimelineLike> })
        | null;
      const doc = iframe.contentDocument;
      if (!win || !doc) return;

      if (transparent) {
        doc.documentElement.style.background = "transparent";
        doc.body.style.background = "transparent";
      }

      const stage = doc.querySelector<HTMLElement>("[data-composition-id]");
      const id = compositionId || stage?.dataset.compositionId || "";

      const waitForTimeline = () => {
        if (cancelled) return;
        const tl =
          (id && win.__timelines?.[id]) ||
          Object.values(win.__timelines || {})[0];
        if (tl) {
          tl.pause();
          tlRef.current = tl;
          Promise.resolve(doc.fonts?.ready).finally(() => {
            if (cancelled) return;
            tl.seek(0, false);
            setReady(true);
            continueRender(handle);
          });
          return;
        }
        pollId = window.setTimeout(waitForTimeline, 30);
      };

      waitForTimeline();
    };

    iframe.addEventListener("load", onLoad);
    return () => {
      cancelled = true;
      if (pollId) window.clearTimeout(pollId);
      iframe.removeEventListener("load", onLoad);
    };
  }, [src, compositionId, transparent, handle]);

  useEffect(() => {
    if (!ready || !tlRef.current) return;
    tlRef.current.seek(frame / fps, false);
  }, [frame, fps, ready]);

  return (
    <AbsoluteFill>
      <iframe
        ref={iframeRef}
        src={`${staticFile(src)}#play=0`}
        title={compositionId || src}
        style={{
          width,
          height,
          border: 0,
          display: "block",
          background: "transparent",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
