---
title: "Progressive Web App (PWA)"
date: 2026-11-08
tags: [concept, frontend, mobile]
---
# Progressive Web App (PWA)

## What it is
A PWA is a website that can behave like an installed app:
- **Installable:** "Add to Home Screen" puts an icon on your phone that opens full-screen without browser bars.
- **Push notifications** (planned, P8): "Your RB was ruled OUT" arrives even when the app is closed.
- **Fast/offline-tolerant:** cached screens load instantly and show the last data if the connection drops.

### The pieces
- **Web app manifest** (`web/src/app/manifest.ts`): name, icons, colors, start URL. It tells the phone how to install it.
- **Service worker:** a small script the browser runs in the background. It caches files and receives push messages.
- **Web Push:** the backend sends a message to the browser's push service (using VAPID keys), which wakes the service worker to show a notification.

## Where it lives in the code
The manifest, the icons and a deliberately small service worker (`web/public/sw.js`) make the app installable. The worker keeps the app's fixed files for speed and shows an offline page when there's no connection; it never stores league data or touches the API ([ADR-038](../Decisions/ADR-038-Service-Worker-Scope.md)). If the signal drops while the app is open, the last numbers stay on screen with their time ([ADR-100](../Decisions/ADR-100-P6-Offline-Keeps-Data-While-Open.md)); saving them on the phone for later is still open (backlog U-11). Settings has an "Add it to your home screen" card: an Install button where the browser offers one, Share-sheet steps on iPhone. P8 adds push alerts, because they need a public HTTPS address, sent by a worker job ([Job Queues](Job-Queues-and-Redis.md)). iPhones support web push only for PWAs **installed to the home screen**, so the app should prompt iPhone users to install.

Related: [ADR-038](../Decisions/ADR-038-Service-Worker-Scope.md) · [ADR-010](../Decisions/ADR-010-PWA.md) · [TypeScript, React, Next.js](TypeScript-React-NextJS.md)
