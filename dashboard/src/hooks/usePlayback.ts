import { useCallback, useEffect, useRef, useState } from "react";

/** Shared hour playback: 0..23 with play/pause and step controls. */
export function usePlayback(maxHour = 23, intervalMs = 650) {
  const [hour, setHour] = useState(0);
  const [playing, setPlaying] = useState(false);
  const timer = useRef<number | null>(null);

  const stop = useCallback(() => {
    setPlaying(false);
    if (timer.current != null) {
      window.clearInterval(timer.current);
      timer.current = null;
    }
  }, []);

  const play = useCallback(() => {
    setPlaying(true);
  }, []);

  const toggle = useCallback(() => {
    setPlaying((p) => !p);
  }, []);

  const step = useCallback(
    (delta: number) => {
      stop();
      setHour((h) => Math.min(maxHour, Math.max(0, h + delta)));
    },
    [maxHour, stop],
  );

  const reset = useCallback(() => {
    stop();
    setHour(0);
  }, [stop]);

  useEffect(() => {
    if (!playing) {
      if (timer.current != null) {
        window.clearInterval(timer.current);
        timer.current = null;
      }
      return;
    }
    timer.current = window.setInterval(() => {
      setHour((h) => {
        if (h >= maxHour) {
          setPlaying(false);
          return h;
        }
        return h + 1;
      });
    }, intervalMs);
    return () => {
      if (timer.current != null) window.clearInterval(timer.current);
    };
  }, [playing, maxHour, intervalMs]);

  return { hour, setHour, playing, play, stop, toggle, step, reset };
}
