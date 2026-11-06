import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type { Paginated } from "@/types/admin";
import type {
  Advertisement,
  AdvertisementDetails,
  AdListQuery,
  AdSettings,
  AdSettingsPayload,
  CreateAdvertisementPayload,
  UpdateAdvertisementPayload,
} from "@/types/advertisement";

const LIST_TAG = { type: "Advertisement" as const, id: "LIST" };
const SETTINGS_TAG = { type: "Advertisement" as const, id: "SETTINGS" };

/**
 * Both write endpoints take multipart/form-data. Undefined fields are skipped so
 * a partial edit never blanks a value, and Content-Type is left to the browser
 * so it can attach the multipart boundary.
 */
function toAdFormData(payload: Record<string, string | number | boolean | File | undefined | null>): FormData {
  const formData = new FormData();
  Object.entries(payload).forEach(([key, value]) => {
    if (value === undefined || value === null) return;
    formData.append(key, value instanceof File ? value : String(value));
  });
  return formData;
}

export const advertisementsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getAdvertisements: builder.query<Paginated<Advertisement>, AdListQuery | void>({
      query: (params) => ({
        url: "/admin/advertisements",
        params: cleanParams({ page: 1, size: 10, status: "All", ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        LIST_TAG,
        ...(result?.items ?? []).map((ad) => ({ type: "Advertisement" as const, id: ad.id })),
      ],
    }),

    getAdvertisementById: builder.query<AdvertisementDetails, string>({
      query: (adId) => `/admin/advertisements/${adId}`,
      providesTags: (_result, _error, adId) => [{ type: "Advertisement", id: adId }],
    }),

    createAdvertisement: builder.mutation<Advertisement, CreateAdvertisementPayload>({
      query: (payload) => ({
        url: "/admin/advertisements",
        method: "POST",
        body: toAdFormData({ ...payload }),
      }),
      invalidatesTags: [LIST_TAG],
    }),

    updateAdvertisement: builder.mutation<Advertisement, UpdateAdvertisementPayload>({
      query: ({ adId, ...payload }) => ({
        url: `/admin/advertisements/${adId}`,
        method: "PATCH",
        body: toAdFormData({ ...payload }),
      }),
      invalidatesTags: (_r, _e, { adId }) => [LIST_TAG, { type: "Advertisement", id: adId }],
    }),

    // Responds with a bare confirmation string.
    deleteAdvertisement: builder.mutation<string, string>({
      query: (adId) => ({
        url: `/admin/advertisements/${adId}`,
        method: "DELETE",
      }),
      invalidatesTags: (_r, _e, adId) => [LIST_TAG, { type: "Advertisement", id: adId }],
    }),

    getAdSettings: builder.query<AdSettings, void>({
      query: () => "/admin/advertisements/settings",
      providesTags: [SETTINGS_TAG],
    }),

    updateAdSettings: builder.mutation<AdSettings, AdSettingsPayload>({
      query: (body) => ({
        url: "/admin/advertisements/settings",
        method: "PUT",
        body,
      }),
      invalidatesTags: [SETTINGS_TAG],
    }),
  }),
});

export const {
  useGetAdvertisementsQuery,
  useGetAdvertisementByIdQuery,
  useCreateAdvertisementMutation,
  useUpdateAdvertisementMutation,
  useDeleteAdvertisementMutation,
  useGetAdSettingsQuery,
  useUpdateAdSettingsMutation,
} = advertisementsApi;
