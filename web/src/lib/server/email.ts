import "server-only";

import { env } from "./env";
import { canLogMagicLinks } from "./policy";

/**
 * Sends the magic sign-in link (ADR-029: Resend).
 *
 * Without RESEND_API_KEY, the link is printed to the server log so sign-in works with no email
 * account, but only when the app's address is on this machine (policy.ts). Anywhere else a
 * missing key is an error.
 */
export async function sendMagicLinkEmail(to: string, url: string): Promise<void> {
  if (!env.resendApiKey) {
    if (!canLogMagicLinks(env.appUrl, false)) {
      throw new Error("RESEND_API_KEY is not set: cannot send sign-in email");
    }
    console.info(`\n[local] Magic sign-in link for ${to}:\n${url}\n`);
    return;
  }
  const response = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.resendApiKey}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.emailFrom,
      to,
      subject: "Your No Huddle sign-in link",
      text: `Sign in to No Huddle:\n\n${url}\n\nThis link works once and expires in 10 minutes. If you didn't ask for it, ignore this email.`,
      html: magicLinkHtml(url),
    }),
  });
  if (!response.ok) {
    throw new Error(`Resend rejected the sign-in email: HTTP ${response.status}`);
  }
}

/**
 * Emails the signed-in user a link to the ESPN cookie step, to open on a computer (ADR-051).
 * Same rules as the sign-in email: Resend, or the local log on a developer machine only.
 */
export async function sendEspnLinkEmail(to: string, url: string): Promise<void> {
  if (!env.resendApiKey) {
    if (!canLogMagicLinks(env.appUrl, false)) {
      throw new Error("RESEND_API_KEY is not set: cannot send email");
    }
    console.info(`\n[local] ESPN connect link for ${to}:\n${url}\n`);
    return;
  }
  const safe = url.replace(/"/g, "&quot;");
  const response = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.resendApiKey}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.emailFrom,
      to,
      subject: "Finish connecting ESPN to No Huddle",
      text: `Open this link on a computer where you're signed in to ESPN to finish connecting your league:\n\n${url}\n\nYou'll copy two values from your browser. If you didn't ask for this, ignore this email.`,
      html: `<div style="font-family:Arial,sans-serif;background:#eef0ea;color:#12140f;padding:32px">
  <div style="max-width:420px;margin:0 auto;background:#ffffff;border:1px solid #d8dcd3;border-radius:10px;padding:28px">
    <h1 style="font-size:20px;font-weight:800;margin:0 0 12px">No Huddle</h1>
    <p style="color:#3a3f36;margin:0 0 20px">Open this on a computer where you're signed in to ESPN to finish connecting your league.</p>
    <a href="${safe}" style="display:inline-block;background:#c8f031;color:#12140f;font-weight:800;text-decoration:none;padding:12px 20px;border-radius:6px">Finish connecting ESPN</a>
    <p style="color:#5b6157;font-size:12px;margin:20px 0 0">If you didn't ask for this, you can ignore it.</p>
  </div></div>`,
    }),
  });
  if (!response.ok) {
    throw new Error(`Resend rejected the ESPN link email: HTTP ${response.status}`);
  }
}

function magicLinkHtml(url: string): string {
  const safe = url.replace(/"/g, "&quot;");
  return `<div style="font-family:Arial,sans-serif;background:#eef0ea;color:#12140f;padding:32px">
  <div style="max-width:420px;margin:0 auto;background:#ffffff;border:1px solid #d8dcd3;border-radius:10px;padding:28px">
    <h1 style="font-size:20px;font-weight:800;margin:0 0 12px">No Huddle</h1>
    <p style="color:#3a3f36;margin:0 0 20px">Tap the button to sign in. It works once and expires in 10 minutes.</p>
    <a href="${safe}" style="display:inline-block;background:#c8f031;color:#12140f;font-weight:800;text-decoration:none;padding:12px 20px;border-radius:6px">Sign in</a>
    <p style="color:#5b6157;font-size:12px;margin:20px 0 0">If you didn't ask for this, you can ignore it.</p>
  </div></div>`;
}
