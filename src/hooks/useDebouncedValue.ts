"use client";

import { useEffect, useState } from "react";

/**
 * Delays propagating a fast-changing value (e.g. a search box) so we issue one
 * request per pause instead of one per keystroke.
 */
export function useDebouncedValue<T>(value: T, delay = 400): T {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debounced;
}
