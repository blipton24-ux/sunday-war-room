import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, useTransition } from "react";

/**
 * How long a picked screen may take before it is given up on. Well past a slow connection that
 * still works, so More doesn't let go and then light up again when the screen arrives.
 */
const GIVE_UP_MS = 20_000;

/**
 * Going to a screen picked in the More sheet (ADR-172). `going` is true until that screen shows,
 * so More stays marked and the mark doesn't bounce; the transition also ends when another tap
 * replaces it. Some failed navigations never end it (the request is dropped and the page isn't
 * replaced), so it is also given up after a while, when the page is shown again, or by `forget`.
 */
export function useGoFromMore() {
  const router = useRouter();
  const [pending, start] = useTransition();
  const [wanted, setWanted] = useState(false);
  const going = wanted && pending;
  const go = useCallback(
    (href: string) => {
      setWanted(true);
      start(() => router.push(href));
    },
    [router],
  );
  const forget = useCallback(() => setWanted(false), []);

  useEffect(() => {
    if (!going) return;
    const shown = () => document.visibilityState === "visible" && forget();
    const timer = setTimeout(forget, GIVE_UP_MS);
    window.addEventListener("pageshow", forget);
    document.addEventListener("visibilitychange", shown);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("pageshow", forget);
      document.removeEventListener("visibilitychange", shown);
    };
  }, [going, forget]);

  return { going, go, forget };
}
