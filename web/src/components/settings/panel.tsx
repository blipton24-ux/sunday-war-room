/**
 * The top of a league or ESPN panel. On a phone it sits in the bottom sheet with a Close; on
 * desktop it is the fixed-height card in the right column, with its red action beside the name so
 * nothing below moves when the selection changes.
 */
import { X } from "lucide-react";

export type PanelVariant = "sheet" | "dock";

export const DOCK = "flex h-48 flex-col overflow-hidden rounded-[10px] bg-raised px-4 pb-4 pt-2 shadow-card";

export function PanelHead({
  title,
  titleId,
  variant,
  onClose,
  action,
}: {
  title: string;
  titleId?: string;
  variant: PanelVariant;
  onClose?: () => void;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex min-h-12 items-center gap-2">
      <h2
        id={titleId}
        title={title}
        className={
          variant === "dock"
            ? "line-clamp-2 min-w-0 flex-1 break-words font-display text-[1.15rem] font-extrabold leading-tight"
            : "min-w-0 flex-1 break-words font-display text-[1.3rem] font-extrabold leading-tight"
        }
      >
        {title}
      </h2>
      {variant === "dock" ? (
        action
      ) : (
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          // Above the sheet's swipe strip, which covers the top 44 px.
          className="relative z-20 grid size-11 shrink-0 place-items-center self-start rounded-md text-ink-lo"
        >
          <X aria-hidden className="size-5" />
        </button>
      )}
    </div>
  );
}
