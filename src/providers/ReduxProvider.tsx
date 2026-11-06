"use client";

import React, { useEffect, useRef } from "react";
import { Provider } from "react-redux";
import { store } from "@/redux/store";
import { hydrateAuth } from "@/redux/features/auth/authSlice";

function AuthHydrator({ children }: { children: React.ReactNode }) {
  const done = useRef(false);

  useEffect(() => {
    if (done.current) return;
    done.current = true;
    store.dispatch(hydrateAuth());
  }, []);

  return <>{children}</>;
}

export default function ReduxProvider({ children }: { children: React.ReactNode }) {
  return (
    <Provider store={store}>
      <AuthHydrator>{children}</AuthHydrator>
    </Provider>
  );
}
