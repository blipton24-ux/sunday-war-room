"use client";

/**
 * Dropdown menu and confirm dialog in the shadcn/ui style (ADR-012): Radix primitives for
 * keyboard and screen-reader behavior, styled with No Huddle tokens.
 */
import { AlertDialog as AD, DropdownMenu as DM } from "radix-ui";
import { useState } from "react";

import { cn } from "@/lib/cn";

export const Menu = DM.Root;
export const MenuTrigger = DM.Trigger;

export function MenuContent({ className, ...props }: DM.DropdownMenuContentProps) {
  return (
    <DM.Portal>
      <DM.Content
        sideOffset={8}
        align="start"
        className={cn(
          "z-50 min-w-52 rounded-[10px] bg-high p-1.5 shadow-pop outline-none animate-fade-up",
          className,
        )}
        {...props}
      />
    </DM.Portal>
  );
}

export function MenuItem({
  className,
  active,
  ...props
}: DM.DropdownMenuItemProps & { active?: boolean }) {
  return (
    <DM.Item
      className={cn(
        "flex min-h-11 cursor-pointer select-none items-center justify-between gap-3 rounded-md px-3 py-2 text-sm font-semibold text-ink-mid outline-none data-[highlighted]:bg-overlay data-[highlighted]:text-ink",
        active && "accent-soft text-accent",
        className,
      )}
      {...props}
    />
  );
}

export function MenuSeparator() {
  return <DM.Separator className="my-1 h-px bg-line-strong" />;
}

// --------------------------------------------------------------------------- confirm dialog
/**
 * While `onConfirm` is running the dialog stays open with its buttons off, so progress is seen.
 * It closes when that finishes, unless it resolves to `false` (the caller is leaving the page).
 */
export function ConfirmDialog({
  trigger,
  title,
  description,
  confirmLabel,
  busyLabel,
  onConfirm,
}: {
  trigger: React.ReactNode;
  title: string;
  description: React.ReactNode;
  confirmLabel: string;
  /** Shown on the confirm button while `onConfirm` runs. */
  busyLabel?: string;
  onConfirm: () => void | Promise<boolean | void>;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  async function confirm(e: React.MouseEvent) {
    e.preventDefault(); // Radix would close the dialog here
    setBusy(true);
    let stay = false;
    try {
      stay = (await onConfirm()) === false;
    } finally {
      if (!stay) {
        setBusy(false);
        setOpen(false);
      }
    }
  }

  return (
    <AD.Root open={open} onOpenChange={(next) => !busy && setOpen(next)}>
      <AD.Trigger asChild>{trigger}</AD.Trigger>
      <AD.Portal>
        <AD.Overlay className="fixed inset-0 z-50 bg-black/50" />
        <AD.Content
          onEscapeKeyDown={(e) => busy && e.preventDefault()}
          className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 -translate-y-1/2 rounded-[10px] bg-raised p-5 shadow-pop"
        >
          <AD.Title className="break-words font-display text-lg font-extrabold">{title}</AD.Title>
          <AD.Description className="mt-2 text-sm text-ink-lo">{description}</AD.Description>
          <div className="mt-5 flex justify-end gap-2">
            <AD.Cancel
              disabled={busy}
              className="min-h-11 rounded-md border-[1.5px] border-line bg-raised px-4 text-sm font-semibold text-ink hover:bg-overlay disabled:text-ink-lo"
            >
              Cancel
            </AD.Cancel>
            {/* Dark ink on the dark theme's light red: white would be under 4.5:1. */}
            <AD.Action
              onClick={confirm}
              disabled={busy}
              aria-busy={busy}
              className="min-h-11 rounded-md bg-bad px-4 text-sm font-bold text-white disabled:bg-overlay disabled:text-ink-lo dark:text-on-brand"
            >
              {busy ? (busyLabel ?? confirmLabel) : confirmLabel}
            </AD.Action>
          </div>
        </AD.Content>
      </AD.Portal>
    </AD.Root>
  );
}
