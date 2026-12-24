"use client";

import { BookOpen, ChevronLeft, ChevronRight, Copy, EllipsisVertical, Share, SquarePlus, X } from "lucide-react";
import { Dialog } from "radix-ui";
import { useState } from "react";

import { Logo } from "@/components/shell/logo";
import { BottomSheet } from "@/components/ui/sheet";

const PICTURE =
  "mt-2 flex min-h-12 items-center gap-2 rounded-md bg-overlay px-3 py-1.5 text-sm font-semibold text-ink-mid";
const HIT = "grid size-9 place-items-center rounded-md border-2 border-accent text-accent";
const TITLE = "min-w-0 flex-1 font-display text-[1.3rem] font-extrabold leading-tight";

/** How to add the app by hand: a sheet on a phone, a dialog on desktop. */
export function InstallSteps({ ios, desktop, onClose }: { ios: boolean; desktop: boolean; onClose: () => void }) {
  const title = "Install No Huddle";
  // The dialog has no Radix trigger to hand focus back to, so remember what opened it.
  const [opener] = useState(() => document.activeElement as HTMLElement | null);
  const close = (
    <button
      type="button"
      onClick={onClose}
      aria-label="Close"
      className="relative z-20 grid size-11 shrink-0 place-items-center rounded-md text-ink-lo"
    >
      <X aria-hidden className="size-5" />
    </button>
  );
  const steps = <Steps ios={ios} />;
  if (!desktop) {
    return (
      <BottomSheet onClose={onClose} label={title} className="max-h-[88%]" trapFocus>
        <div className="flex items-center gap-2">
          <h2 className={TITLE}>{title}</h2>
          {close}
        </div>
        {steps}
      </BottomSheet>
    );
  }
  return (
    <Dialog.Root open onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-scrim" />
        <Dialog.Content
          aria-describedby={undefined}
          onCloseAutoFocus={(e) => {
            e.preventDefault();
            opener?.focus();
          }}
          className="fixed left-1/2 top-1/2 z-50 max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-[10px] bg-raised p-5 shadow-pop"
        >
          <div className="flex items-center gap-2">
            <Dialog.Title className={TITLE}>{title}</Dialog.Title>
            {close}
          </div>
          {steps}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

function Steps({ ios }: { ios: boolean }) {
  return (
    <ol className="mt-3 list-decimal divide-y divide-line rounded-[10px] border border-line">
      {ios ? (
        <>
          <Step title="Tap Share in Safari">
            <div aria-hidden className={`${PICTURE} justify-around`}>
              <ChevronLeft className="size-5" />
              <ChevronRight className="size-5" />
              <span className={HIT}>
                <Share className="size-5" />
              </span>
              <BookOpen className="size-5" />
              <Copy className="size-5" />
            </div>
          </Step>
          <Step title="Choose Add to Home Screen">
            <div aria-hidden className={`${PICTURE} justify-between`}>
              Add to Home Screen
              <SquarePlus className="size-5" />
            </div>
          </Step>
          <Step title="Tap Add">
            <div aria-hidden className={PICTURE}>
              <Logo size={36} />
              No Huddle
              <span className="ml-auto text-accent">Add</span>
            </div>
          </Step>
        </>
      ) : (
        <>
          <Step title="Open your browser's menu">
            <div aria-hidden className={`${PICTURE} justify-end`}>
              <span className={HIT}>
                <EllipsisVertical className="size-5" />
              </span>
            </div>
          </Step>
          <Step title="Choose Install app or Add to Home Screen">
            <div aria-hidden className={PICTURE}>
              <SquarePlus className="size-5" />
              Install app
            </div>
          </Step>
        </>
      )}
    </ol>
  );
}

function Step({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <li className="list-inside p-3 marker:font-bold">
      <b className="text-[0.95rem]">{title}</b>
      {children}
    </li>
  );
}
