/** LIVE and FINAL from the games; PROJ before anything has been scored. Words, never color alone. */
export function StateTag({
  state,
  projected,
}: {
  state: "live" | "final" | null;
  projected: boolean;
}) {
  if (state === "live")
    return (
      <span className="rounded-sm bg-brand px-1.5 py-px font-display text-[0.62rem] font-extrabold text-on-brand">
        LIVE
      </span>
    );
  const word = state === "final" ? "FINAL" : projected ? "PROJ" : null;
  if (!word) return null;
  return (
    <span className="rounded-sm border-[1.5px] border-current px-1 font-display text-[0.58rem] font-extrabold">
      {word}
    </span>
  );
}
