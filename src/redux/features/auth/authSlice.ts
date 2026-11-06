import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { AuthUser, TokenResponse } from "@/types/auth";
import {
  ACCESS_TOKEN_KEY,
  REFRESH_TOKEN_KEY,
  clearAuth,
  getCookie,
  persistAuth,
  readPersistedUser,
} from "@/utils/authStorage";

export interface AuthState {
  user: AuthUser | null;
  accessToken: string | null;
  refreshToken: string | null;
  /** true once the persisted session has been read from cookies/localStorage */
  hydrated: boolean;
  /** email + otp carried between forgot-password -> verify-otp -> reset-password */
  resetEmail: string | null;
  resetOtp: string | null;
}

const initialState: AuthState = {
  user: null,
  accessToken: null,
  refreshToken: null,
  hydrated: false,
  resetEmail: null,
  resetOtp: null,
};

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    /** Called once on the client to restore the session from cookies. */
    hydrateAuth: (state) => {
      state.accessToken = getCookie(ACCESS_TOKEN_KEY);
      state.refreshToken = getCookie(REFRESH_TOKEN_KEY);
      state.user = readPersistedUser();
      state.hydrated = true;
    },
    setCredentials: (state, action: PayloadAction<TokenResponse>) => {
      const { access_token, refresh_token, user } = action.payload;
      state.accessToken = access_token;
      state.refreshToken = refresh_token;
      state.user = user ?? state.user;
      state.hydrated = true;
      persistAuth(access_token, refresh_token, state.user);
    },
    setUser: (state, action: PayloadAction<AuthUser | null>) => {
      state.user = action.payload;
      if (state.accessToken && state.refreshToken) {
        persistAuth(state.accessToken, state.refreshToken, action.payload);
      }
    },
    setResetEmail: (state, action: PayloadAction<string | null>) => {
      state.resetEmail = action.payload;
      state.resetOtp = null;
    },
    setResetOtp: (state, action: PayloadAction<string | null>) => {
      state.resetOtp = action.payload;
    },
    clearResetFlow: (state) => {
      state.resetEmail = null;
      state.resetOtp = null;
    },
    logout: (state) => {
      state.user = null;
      state.accessToken = null;
      state.refreshToken = null;
      state.resetEmail = null;
      state.resetOtp = null;
      state.hydrated = true;
      clearAuth();
    },
  },
});

export const {
  hydrateAuth,
  setCredentials,
  setUser,
  setResetEmail,
  setResetOtp,
  clearResetFlow,
  logout,
} = authSlice.actions;

export default authSlice.reducer;
