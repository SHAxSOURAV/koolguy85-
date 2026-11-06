import { baseApi } from "@/redux/api/baseApi";
import type {
  ChangePasswordPayload,
  ForgotPasswordPayload,
  MessageResponse,
  RefreshPayload,
  ResetPasswordPayload,
  SigninPayload,
  TokenResponse,
} from "@/types/auth";
import { decodeJwtRole, isAdminRole } from "@/utils/authStorage";
import { logout, setCredentials } from "./authSlice";

export const authApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    signin: builder.mutation<TokenResponse, SigninPayload>({
      query: (body) => ({
        url: "/auth/signin",
        method: "POST",
        body,
      }),
      async onQueryStarted(_arg, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          const role = data.user?.role || decodeJwtRole(data.access_token);
          if (isAdminRole(role)) {
            dispatch(setCredentials(data));
          } else {
            dispatch(logout());
          }
        } catch {
          /* error surfaced to the caller through the mutation result */
        }
      },
      invalidatesTags: ["Auth"],
    }),

    refreshToken: builder.mutation<TokenResponse, RefreshPayload>({
      query: (body) => ({
        url: "/auth/refresh",
        method: "POST",
        body,
      }),
      async onQueryStarted(_arg, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          const role = data.user?.role || decodeJwtRole(data.access_token);
          if (isAdminRole(role)) {
            dispatch(setCredentials(data));
          } else {
            dispatch(logout());
          }
        } catch {
          dispatch(logout());
        }
      },
    }),

    // The local session teardown lives in `useLogout` — doing it here would
    // reset the API state while this very mutation is still in flight, which
    // leaves the caller's promise hanging.
    signout: builder.mutation<MessageResponse, void>({
      query: () => ({
        url: "/auth/signout",
        method: "POST",
      }),
    }),

    forgotPassword: builder.mutation<MessageResponse, ForgotPasswordPayload>({
      query: (body) => ({
        url: "/auth/forgot-password",
        method: "POST",
        body,
      }),
    }),

    resetPassword: builder.mutation<TokenResponse, ResetPasswordPayload>({
      query: (body) => ({
        url: "/auth/reset-password",
        method: "POST",
        body,
      }),
      async onQueryStarted(_arg, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          const role = data.user?.role || decodeJwtRole(data.access_token);
          if (isAdminRole(role)) {
            dispatch(setCredentials(data));
          } else {
            dispatch(logout());
          }
        } catch {
          /* handled by caller */
        }
      },
      invalidatesTags: ["Auth"],
    }),

    changePassword: builder.mutation<MessageResponse, ChangePasswordPayload>({
      query: (body) => ({
        url: "/auth/change-password",
        method: "POST",
        body,
      }),
    }),
  }),
  overrideExisting: false,
});

export const {
  useSigninMutation,
  useRefreshTokenMutation,
  useSignoutMutation,
  useForgotPasswordMutation,
  useResetPasswordMutation,
  useChangePasswordMutation,
} = authApi;
