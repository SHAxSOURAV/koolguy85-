import { baseApi } from "@/redux/api/baseApi";
import type {
  AdminProfile,
  UpdateAdminPasswordPayload,
  UpdateAdminPasswordResponse,
  UpdateAdminProfilePayload,
} from "@/types/admin";

const PROFILE_TAG = { type: "Profile" as const, id: "ME" };

/**
 * The PATCH expects multipart/form-data. We deliberately omit empty fields so a
 * partial edit never blanks out a value the admin didn't touch, and we never set
 * Content-Type by hand — the browser must add the multipart boundary itself.
 */
function toProfileFormData({ full_name, phone_number, email, file }: UpdateAdminProfilePayload): FormData {
  const formData = new FormData();
  if (full_name !== undefined) formData.append("full_name", full_name);
  if (phone_number !== undefined) formData.append("phone_number", phone_number);
  if (email !== undefined) formData.append("email", email);
  if (file) formData.append("file", file);
  return formData;
}

export const profileApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getAdminProfile: builder.query<AdminProfile, void>({
      query: () => "/admin/profile",
      providesTags: [PROFILE_TAG],
    }),

    updateAdminProfile: builder.mutation<AdminProfile, UpdateAdminProfilePayload>({
      query: (payload) => ({
        url: "/admin/profile",
        method: "PATCH",
        body: toProfileFormData(payload),
      }),
      // Write the server's own copy straight into the cache so the header and
      // the profile card update together, without a second round trip.
      async onQueryStarted(_payload, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            profileApi.util.updateQueryData("getAdminProfile", undefined, () => data)
          );
        } catch {
          /* surfaced to the caller via the mutation result */
        }
      },
      invalidatesTags: [PROFILE_TAG],
    }),

    updateAdminPassword: builder.mutation<UpdateAdminPasswordResponse, UpdateAdminPasswordPayload>({
      query: (body) => ({
        url: "/admin/profile/password",
        method: "PATCH",
        body,
      }),
      async onQueryStarted(_payload, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          if (data.profile) {
            dispatch(
              profileApi.util.updateQueryData("getAdminProfile", undefined, () => data.profile)
            );
          }
        } catch {
          /* surfaced to the caller via the mutation result */
        }
      },
    }),
  }),
});

export const {
  useGetAdminProfileQuery,
  useUpdateAdminProfileMutation,
  useUpdateAdminPasswordMutation,
} = profileApi;
