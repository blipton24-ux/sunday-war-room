/**
 * Which button of the phone's tab bar is marked: an index into `tabs`, `tabs.length` for More
 * (its sheet is open, or the screen lives under it), or -1 for neither.
 */
export function selectedTab(path: string, tabs: string[], underMore: string[], moreOpen: boolean): number {
  if (moreOpen) return tabs.length;
  const tab = tabs.findIndex((href) => isScreen(path, href));
  if (tab >= 0) return tab;
  return underMore.some((href) => isScreen(path, href)) ? tabs.length : -1;
}

export function isScreen(path: string, href: string): boolean {
  return href === "/" ? path === "/" : path.startsWith(href);
}
