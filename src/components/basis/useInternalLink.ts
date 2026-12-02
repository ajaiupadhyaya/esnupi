import { useCallback } from "react";
import { useRouteTransition } from "@/components/layout/RouteTransition";

/** A plain click goes through the site's route transition; modified clicks stay native. */
export function useInternalLink() {
  const routeTransition = useRouteTransition();
  return useCallback(
    (path: string) => (e: React.MouseEvent<HTMLAnchorElement>) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      routeTransition.goto(path);
    },
    [routeTransition],
  );
}

export type InternalLink = ReturnType<typeof useInternalLink>;
