"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { ConfirmDialog } from "@/components/ui/menu";
import { Skeleton } from "@/components/ui/primitives";
import { useToast } from "@/components/ui/toast";
import type { Schemas } from "@/lib/api/client";
import { useDeleteAccount } from "@/lib/api/queries";
import { authClient } from "@/lib/auth-client";
import { cn } from "@/lib/cn";
import { loadState } from "@/lib/settings";

import { ListCard, ROW, SECONDARY, TAP_ROW } from "./parts";

/** Who you are, the app's only Sign out (ADR-163), and deleting the account. */
export function AccountCard({ me, online }: { me: UseQueryResult<Schemas["MeOut"]>; online: boolean }) {
  const router = useRouter();
  const toast = useToast();
  const deleteAccount = useDeleteAccount();
  const [leaving, setLeaving] = useState(false);
  const load = loadState(me);

  function toSignIn() {
    router.replace("/sign-in");
    router.refresh();
  }

  async function signOut() {
    setLeaving(true);
    try {
      const { error } = await authClient.signOut();
      if (error) throw error;
      toSignIn();
    } catch {
      toast("Couldn't sign out. Try again.");
      setLeaving(false);
    }
  }

  async function confirmDelete() {
    try {
      await deleteAccount.mutateAsync();
    } catch {
      toast("Couldn't delete the account. Try again.");
      return;
    }
    await authClient.signOut().catch(() => {});
    toSignIn();
    return false; // stay busy until the sign-in page is there
  }

  return (
    <ListCard>
      <div className={ROW}>
        <span className="min-w-0 flex-1">
          {load === "failed" && (
            <span role="alert" className="block text-sm font-bold text-bad">
              Couldn&apos;t load your account.
            </span>
          )}
          {load === "loading" && <Skeleton className="h-3 w-1/2 rounded bg-high" />}
          {me.data && (
            <>
              <span className="block truncate font-bold">{me.data.name || me.data.email}</span>
              {me.data.name && <span className="block truncate text-[0.8rem] text-ink-lo">{me.data.email}</span>}
            </>
          )}
        </span>
        {load === "failed" && (
          <button type="button" className={SECONDARY} onClick={() => void me.refetch()}>
            Try again
          </button>
        )}
        <button type="button" className={SECONDARY} onClick={signOut} disabled={!online || leaving}>
          {leaving ? "Signing out…" : "Sign out"}
        </button>
      </div>
      <ConfirmDialog
        title="Delete your account?"
        description="This can't be undone."
        confirmLabel="Delete"
        busyLabel="Deleting…"
        onConfirm={confirmDelete}
        trigger={
          <button type="button" className={cn(TAP_ROW, "font-bold text-bad")} disabled={!online}>
            Delete account
          </button>
        }
      />
    </ListCard>
  );
}
